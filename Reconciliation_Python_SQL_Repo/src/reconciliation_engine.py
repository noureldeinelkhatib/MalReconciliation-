import pandas as pd
import numpy as np

def run_reconciliation(settlement_path: str, erp_path: str) -> pd.DataFrame:
    """
    Executes the reconciliation matching logic between Settlement records and ERP journal entries.
    
    Args:
        settlement_path (str): File path to the Silver-layer settlement data (e.g., Parquet).
        erp_path (str): File path to the Silver-layer ERP journal data.
        
    Returns:
        pd.DataFrame: The Gold-layer truth table with categorized exceptions.
    """
    
    # -------------------------------------------------------------------------
    # 1. LOAD DATA
    # -------------------------------------------------------------------------
    # In production, these paths would point to S3 URIs (e.g., s3://bucket/silver/...)
    df_stl = pd.read_parquet(settlement_path)
    df_erp = pd.read_parquet(erp_path)
    
    # Ensure posting dates are parsed as proper datetime objects for time-delta calculations
    df_stl['posting_date'] = pd.to_datetime(df_stl['posting_date'], utc=True)
    df_erp['posting_date'] = pd.to_datetime(df_erp['posting_date'], utc=True)
    
    # -------------------------------------------------------------------------
    # 2. THE MATCHING ENGINE (FULL OUTER JOIN)
    # -------------------------------------------------------------------------
    # We perform a full outer join on the unique transaction_id. 
    # 'suffixes' prevents column name collisions (e.g., amount_stl vs amount_erp).
    # 'indicator=True' adds a special `_merge` column telling us where the record originated.
    df_rec = pd.merge(
        df_stl, 
        df_erp, 
        on='transaction_id', 
        how='outer', 
        suffixes=('_stl', '_erp'),
        indicator=True
    )
    
    # -------------------------------------------------------------------------
    # 3. EXCEPTION CATEGORIZATION LOGIC
    # -------------------------------------------------------------------------
    # Initialize the default status
    df_rec['rec_status'] = 'UNKNOWN_EXCEPTION'
    
    # A. Exact Match (1:1)
    # Record exists in both systems AND the financial amounts match exactly.
    exact_match_mask = (
        (df_rec['_merge'] == 'both') & 
        (df_rec['amount_stl'] == df_rec['amount_erp'])
    )
    df_rec.loc[exact_match_mask, 'rec_status'] = 'EXACT_MATCH'
    
    # B. Timing Difference
    # Amounts match, but the posting_date differs by up to 72 hours (259,200 seconds).
    # Useful for delays across weekends or bank holidays.
    time_diff_seconds = (df_rec['posting_date_stl'] - df_rec['posting_date_erp']).dt.total_seconds().abs()
    
    timing_diff_mask = (
        (df_rec['_merge'] == 'both') & 
        (df_rec['amount_stl'] == df_rec['amount_erp']) &
        (time_diff_seconds > 0) & 
        (time_diff_seconds <= 259200)
    )
    # Note: If a record qualifies for both exact match (amounts) AND timing difference (dates),
    # we override the EXACT_MATCH status with TIMING_DIFFERENCE for audit clarity.
    df_rec.loc[timing_diff_mask, 'rec_status'] = 'TIMING_DIFFERENCE'
    
    # C. Amount Variance
    # Exists in both, but amounts differ slightly (e.g., FX spread or acquiring fee).
    # For this example, we tolerate variances up to $0.50.
    variance_mask = (
        (df_rec['_merge'] == 'both') & 
        (df_rec['amount_stl'] != df_rec['amount_erp']) &
        (np.abs(df_rec['amount_stl'] - df_rec['amount_erp']) <= 0.50)
    )
    df_rec.loc[variance_mask, 'rec_status'] = 'AMOUNT_VARIANCE_MINOR'
    
    # D. Unmatched (Orphans)
    # 'left_only' means the record is in Settlement but missing from ERP.
    # 'right_only' means the record is in ERP but missing from Settlement.
    df_rec.loc[df_rec['_merge'] == 'left_only', 'rec_status'] = 'ORPHAN_SETTLEMENT'
    df_rec.loc[df_rec['_merge'] == 'right_only', 'rec_status'] = 'ORPHAN_ERP'
    
    # -------------------------------------------------------------------------
    # 4. CLEANUP AND RETURN
    # -------------------------------------------------------------------------
    # Drop the internal merge indicator column before returning the final Gold table
    df_rec = df_rec.drop(columns=['_merge'])
    
    return df_rec

# Example Usage (Commented out):
# gold_table = run_reconciliation('s3://silver-bucket/settlement.parquet', 's3://silver-bucket/erp.parquet')
# gold_table.to_parquet('s3://gold-bucket/reconciled_results.parquet')
