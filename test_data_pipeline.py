"""
Test script to validate PROJECT DRISHTI data loading logic
Run this before launching the full dashboard
"""

import pandas as pd
from pathlib import Path
import sys

def test_data_loading():
    """Test the data loading pipeline"""
    
    print("🔍 PROJECT DRISHTI - Data Pipeline Test\n")
    print("=" * 60)
    
    # Define data directories
    data_dirs = {
        'enrolment': 'api_data_aadhar_enrolment',
        'demographic': 'api_data_aadhar_demographic',
        'biometric': 'api_data_aadhar_biometric'
    }
    
    datasets = {}
    
    # Test 1: Check if directories exist
    print("\n📁 Test 1: Checking data directories...")
    for key, dirname in data_dirs.items():
        if Path(dirname).exists():
            print(f"  ✅ {dirname} - Found")
        else:
            print(f"  ❌ {dirname} - NOT FOUND")
            return False
    
    # Test 2: Load CSV files
    print("\n📊 Test 2: Loading CSV files...")
    for key, dirname in data_dirs.items():
        csv_files = list(Path(dirname).glob('*.csv'))
        
        if not csv_files:
            print(f"  ❌ No CSV files found in {dirname}")
            return False
        
        print(f"  📄 {dirname}: Found {len(csv_files)} CSV files")
        
        # Load and concatenate
        df_list = []
        for csv_file in csv_files:
            try:
                df_chunk = pd.read_csv(csv_file, encoding='utf-8')
                df_list.append(df_chunk)
                print(f"    ✅ Loaded {csv_file.name} ({len(df_chunk):,} rows)")
            except Exception as e:
                print(f"    ❌ Failed to load {csv_file.name}: {e}")
                return False
        
        if df_list:
            datasets[key] = pd.concat(df_list, ignore_index=True)
            print(f"  ✅ Total {key} records: {len(datasets[key]):,}")
    
    # Test 3: Verify columns
    print("\n🔍 Test 3: Verifying column names...")
    
    expected_columns = {
        'enrolment': ['date', 'state', 'district', 'pincode', 'age_0_5', 'age_5_17', 'age_18_greater'],
        'demographic': ['date', 'state', 'district', 'pincode', 'demo_age_5_17', 'demo_age_17_'],
        'biometric': ['date', 'state', 'district', 'pincode', 'bio_age_5_17', 'bio_age_17_']
    }
    
    for key, expected_cols in expected_columns.items():
        actual_cols = datasets[key].columns.tolist()
        if set(expected_cols) == set(actual_cols):
            print(f"  ✅ {key}: All columns present")
        else:
            print(f"  ❌ {key}: Column mismatch")
            print(f"    Expected: {expected_cols}")
            print(f"    Actual: {actual_cols}")
            return False
    
    # Test 4: Aggregate data
    print("\n📈 Test 4: Aggregating data by state and district...")
    
    enrol_agg = datasets['enrolment'].groupby(['state', 'district']).agg({
        'age_0_5': 'sum',
        'age_5_17': 'sum',
        'age_18_greater': 'sum'
    }).reset_index()
    print(f"  ✅ Enrolment aggregated: {len(enrol_agg):,} districts")
    
    demo_agg = datasets['demographic'].groupby(['state', 'district']).agg({
        'demo_age_17_': 'sum'
    }).reset_index()
    print(f"  ✅ Demographic aggregated: {len(demo_agg):,} districts")
    
    bio_agg = datasets['biometric'].groupby(['state', 'district']).agg({
        'bio_age_5_17': 'sum'
    }).reset_index()
    print(f"  ✅ Biometric aggregated: {len(bio_agg):,} districts")
    
    # Test 5: Merge datasets
    print("\n🔗 Test 5: Merging datasets (outer join)...")
    
    master = enrol_agg.merge(demo_agg, on=['state', 'district'], how='outer')
    master = master.merge(bio_agg, on=['state', 'district'], how='outer')
    master = master.fillna(0)
    
    print(f"  ✅ Master dataset created: {len(master):,} districts")
    
    # Test 6: Calculate DRAM metrics
    print("\n🎯 Test 6: Calculating DRAM metrics...")
    
    master['Migration_Stress'] = master['demo_age_17_']
    master['Future_Liability'] = master['age_0_5']
    master['Current_Load'] = master['bio_age_5_17']
    
    print(f"  ✅ Migration Stress - Total: {master['Migration_Stress'].sum():,.0f}")
    print(f"  ✅ Future Liability - Total: {master['Future_Liability'].sum():,.0f}")
    print(f"  ✅ Current Load - Total: {master['Current_Load'].sum():,.0f}")
    
    # Test 7: Display sample data
    print("\n📊 Test 7: Sample data preview...")
    print("\nTop 5 districts by Migration Stress:")
    top_migration = master.nlargest(5, 'Migration_Stress')[['state', 'district', 'Migration_Stress']]
    print(top_migration.to_string(index=False))
    
    print("\nTop 5 districts by Future Liability:")
    top_liability = master.nlargest(5, 'Future_Liability')[['state', 'district', 'Future_Liability']]
    print(top_liability.to_string(index=False))
    
    print("\nTop 5 districts by Current Load:")
    top_current = master.nlargest(5, 'Current_Load')[['state', 'district', 'Current_Load']]
    print(top_current.to_string(index=False))
    
    # Test 8: Recommendation logic
    print("\n🎯 Test 8: Testing recommendation logic...")
    
    migration_threshold = master['Migration_Stress'].quantile(0.90)
    liability_threshold = master['Future_Liability'].quantile(0.80)
    
    mseva_districts = (master['Migration_Stress'] >= migration_threshold).sum()
    vidya_districts = (master['Future_Liability'] >= liability_threshold).sum()
    
    print(f"  ✅ Districts needing M-Seva vans: {mseva_districts}")
    print(f"  ✅ Districts needing Vidya-Setu camps: {vidya_districts}")
    
    # Final summary
    print("\n" + "=" * 60)
    print("🎉 ALL TESTS PASSED!")
    print("=" * 60)
    print(f"\n📊 Data Summary:")
    print(f"  • Total Enrolment Records: {len(datasets['enrolment']):,}")
    print(f"  • Total Demographic Records: {len(datasets['demographic']):,}")
    print(f"  • Total Biometric Records: {len(datasets['biometric']):,}")
    print(f"  • Unique Districts: {len(master):,}")
    print(f"  • Unique States: {master['state'].nunique()}")
    print(f"\n✅ Dashboard is ready to launch!")
    print(f"\nRun: streamlit run app.py")
    
    return True

if __name__ == "__main__":
    try:
        success = test_data_loading()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
