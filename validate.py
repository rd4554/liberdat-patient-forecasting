#!/usr/bin/env python3
"""
Liberdat Patient Activity Forecasting - Testing & Validation Suite

This script validates the entire pipeline and ensures all components work correctly.
Run after notebook execution to verify all outputs.

Usage:
    python validate.py --notebook-dir ./notebooks --output-dir ./output
"""

import json
import pickle
from pathlib import Path
import argparse
import sys
import pandas as pd
import numpy as np


class ValidationSuite:
    """Comprehensive validation of pipeline outputs"""
    
    def __init__(self, notebook_dir='./notebooks', output_dir='./output'):
        self.notebook_dir = Path(notebook_dir)
        self.output_dir = Path(output_dir)
        self.results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
    
    def run_all_checks(self):
        """Run all validation checks"""
        print("\n" + "="*70)
        print("LIBERDAT PIPELINE VALIDATION SUITE")
        print("="*70 + "\n")
        
        # Check output files
        self._check_forecast_csv()
        self._check_model_files()
        self._check_feature_columns()
        self._check_metadata()
        self._check_data_consistency()
        
        # Print summary
        self._print_summary()
        
        return len(self.results['failed']) == 0
    
    def _check_forecast_csv(self):
        """Validate forecast_365day.csv"""
        print("Checking forecast CSV...")
        forecast_file = self.output_dir / 'forecast_365day.csv'
        
        try:
            if not forecast_file.exists():
                self.results['failed'].append("forecast_365day.csv not found")
                return
            
            df = pd.read_csv(forecast_file)
            
            # Check shape
            if len(df) != 365:
                self.results['warnings'].append(
                    f"Forecast has {len(df)} rows, expected 365"
                )
            
            # Check columns
            required_cols = ['Date', 'Predicted_Steps', 'Trend_Component', 'Exogenous_Impact']
            missing_cols = [c for c in required_cols if c not in df.columns]
            if missing_cols:
                self.results['failed'].append(
                    f"Missing columns in forecast: {missing_cols}"
                )
                return
            
            # Check data types
            if not pd.api.types.is_numeric_dtype(df['Predicted_Steps']):
                self.results['warnings'].append("Predicted_Steps is not numeric")
            
            # Check value ranges
            if df['Predicted_Steps'].min() < 0:
                self.results['warnings'].append(
                    "Negative step predictions detected"
                )
            
            if df['Predicted_Steps'].max() > 50000:
                self.results['warnings'].append(
                    "Unusually high step predictions (>50,000)"
                )
            
            self.results['passed'].append("✓ forecast_365day.csv valid")
            
        except Exception as e:
            self.results['failed'].append(f"Error reading forecast CSV: {e}")
    
    def _check_model_files(self):
        """Validate model pickle files"""
        print("Checking model files...")
        
        # Check model file exists
        model_files = list(self.output_dir.glob('model_*.pkl'))
        if not model_files:
            self.results['failed'].append("No model pickle file found")
            return
        
        # Try to load model
        try:
            with open(model_files[0], 'rb') as f:
                model = pickle.load(f)
            self.results['passed'].append(
                f"✓ Model file loadable ({model_files[0].name})"
            )
        except Exception as e:
            self.results['failed'].append(f"Cannot load model file: {e}")
            return
        
        # Check for predict method
        if not hasattr(model, 'predict'):
            self.results['failed'].append("Model does not have predict method")
        else:
            self.results['passed'].append("✓ Model has predict method")
        
        # Check scaler file
        scaler_file = self.output_dir / 'feature_scaler.pkl'
        try:
            with open(scaler_file, 'rb') as f:
                scaler = pickle.load(f)
            self.results['passed'].append("✓ Feature scaler loadable")
        except Exception as e:
            self.results['failed'].append(f"Cannot load scaler: {e}")
    
    def _check_feature_columns(self):
        """Validate feature_columns.json"""
        print("Checking feature columns...")
        
        features_file = self.output_dir / 'feature_columns.json'
        
        try:
            with open(features_file, 'r') as f:
                features = json.load(f)
            
            if not isinstance(features, list):
                self.results['failed'].append("feature_columns.json is not a list")
                return
            
            if len(features) == 0:
                self.results['failed'].append("feature_columns.json is empty")
                return
            
            if len(features) < 30:
                self.results['warnings'].append(
                    f"Only {len(features)} features, expected 40+"
                )
            
            # Check for duplicates
            if len(features) != len(set(features)):
                self.results['failed'].append("Duplicate feature names found")
            else:
                self.results['passed'].append(f"✓ {len(features)} unique features")
            
            # Check for required feature types
            required_types = ['daily_step_count', 'day_of_week', 'rolling_avg']
            found_types = any(
                any(req in f for f in features) for req in required_types
            )
            if not found_types:
                self.results['warnings'].append(
                    "Missing expected feature types"
                )
            
        except Exception as e:
            self.results['failed'].append(f"Error reading feature columns: {e}")
    
    def _check_metadata(self):
        """Validate model_metadata.json"""
        print("Checking metadata...")
        
        metadata_file = self.output_dir / 'model_metadata.json'
        
        try:
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
            
            # Check required fields
            required_fields = ['model_type', 'model_version', 'training_date', 
                             'historical_data_range', 'forecast_period', 
                             'performance_metrics']
            missing_fields = [f for f in required_fields if f not in metadata]
            
            if missing_fields:
                self.results['warnings'].append(
                    f"Missing metadata fields: {missing_fields}"
                )
            else:
                self.results['passed'].append("✓ Metadata complete")
            
            # Check performance metrics
            perf = metadata.get('performance_metrics', {})
            if 'multivariate_model' in perf:
                ml_perf = perf['multivariate_model']
                if ml_perf.get('rmse', 0) > 1000:
                    self.results['warnings'].append(
                        f"High RMSE: {ml_perf.get('rmse'):.0f}"
                    )
                else:
                    self.results['passed'].append(
                        f"✓ Performance metrics reasonable "
                        f"(RMSE: {ml_perf.get('rmse'):.0f}, "
                        f"R²: {ml_perf.get('r2'):.3f})"
                    )
            
        except Exception as e:
            self.results['failed'].append(f"Error reading metadata: {e}")
    
    def _check_data_consistency(self):
        """Check consistency between files"""
        print("Checking data consistency...")
        
        try:
            # Load files
            forecast_file = self.output_dir / 'forecast_365day.csv'
            features_file = self.output_dir / 'feature_columns.json'
            
            if not forecast_file.exists() or not features_file.exists():
                self.results['warnings'].append("Cannot check consistency (missing files)")
                return
            
            df = pd.read_csv(forecast_file)
            with open(features_file, 'r') as f:
                features = json.load(f)
            
            # Check forecast dates are consecutive
            df['Date'] = pd.to_datetime(df['Date'])
            df = df.sort_values('Date')
            date_diffs = df['Date'].diff().dt.days
            
            if not (date_diffs[1:] == 1).all():
                self.results['warnings'].append("Forecast dates not consecutive")
            else:
                self.results['passed'].append("✓ Forecast dates consecutive")
            
            # Check predictions are reasonable
            pred_stats = df['Predicted_Steps'].describe()
            if pred_stats['mean'] < 100:
                self.results['warnings'].append(
                    f"Mean predictions very low: {pred_stats['mean']:.0f}"
                )
            
            self.results['passed'].append(
                f"✓ Data consistency OK "
                f"(mean: {pred_stats['mean']:.0f}, std: {pred_stats['std']:.0f})"
            )
            
        except Exception as e:
            self.results['failed'].append(f"Error checking consistency: {e}")
    
    def _print_summary(self):
        """Print validation summary"""
        print("\n" + "="*70)
        print("VALIDATION RESULTS")
        print("="*70)
        
        # Print passed checks
        if self.results['passed']:
            print("\n✓ PASSED:")
            for msg in self.results['passed']:
                print(f"  {msg}")
        
        # Print warnings
        if self.results['warnings']:
            print("\n⚠ WARNINGS:")
            for msg in self.results['warnings']:
                print(f"  {msg}")
        
        # Print failed checks
        if self.results['failed']:
            print("\n✗ FAILED:")
            for msg in self.results['failed']:
                print(f"  {msg}")
        
        # Print summary
        print("\n" + "-"*70)
        total = len(self.results['passed']) + len(self.results['failed'])
        passed = len(self.results['passed'])
        
        if self.results['failed']:
            print(f"RESULT: FAILED ({passed}/{total} checks passed)")
            status = 1
        else:
            print(f"RESULT: PASSED ({passed}/{total} checks passed)")
            status = 0
        
        if self.results['warnings']:
            print(f"WARNINGS: {len(self.results['warnings'])} issues found")
        
        print("="*70 + "\n")
        
        return status


def main():
    parser = argparse.ArgumentParser(
        description='Validate Liberdat pipeline outputs'
    )
    parser.add_argument(
        '--notebook-dir',
        default='./notebooks',
        help='Directory with notebooks'
    )
    parser.add_argument(
        '--output-dir',
        default='./output',
        help='Directory with output files'
    )
    
    args = parser.parse_args()
    
    validator = ValidationSuite(
        notebook_dir=args.notebook_dir,
        output_dir=args.output_dir
    )
    
    status = validator.run_all_checks()
    sys.exit(0 if status else 1)


if __name__ == '__main__':
    main()
