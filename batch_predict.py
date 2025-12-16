#!/usr/bin/env python3
"""
Liberdat Patient Activity Forecasting - Batch Prediction Script

This script loads a trained model and generates predictions for new patient data.
Use after running the Jupyter notebook to make predictions on new data.

Usage:
    python batch_predict.py --input new_features.csv --output predictions.csv
"""

import pickle
import json
import argparse
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')


class PatientActivityPredictor:
    """Load and use trained model for predictions"""
    
    def __init__(self, model_dir='./output'):
        """Initialize predictor with model artifacts"""
        self.model_dir = Path(model_dir)
        self.model = None
        self.scaler = None
        self.feature_columns = None
        self.metadata = None
        
        self._load_artifacts()
    
    def _load_artifacts(self):
        """Load model, scaler, and metadata"""
        print("Loading model artifacts...")
        
        # Load model
        model_path = list(self.model_dir.glob('model_*.pkl'))
        if not model_path:
            raise FileNotFoundError("No model file found in output directory")
        
        with open(model_path[0], 'rb') as f:
            self.model = pickle.load(f)
        print(f"✓ Model loaded: {model_path[0].name}")
        
        # Load scaler
        scaler_path = self.model_dir / 'feature_scaler.pkl'
        with open(scaler_path, 'rb') as f:
            self.scaler = pickle.load(f)
        print("✓ Scaler loaded")
        
        # Load feature columns
        features_path = self.model_dir / 'feature_columns.json'
        with open(features_path, 'r') as f:
            self.feature_columns = json.load(f)
        print(f"✓ Feature columns loaded ({len(self.feature_columns)} features)")
        
        # Load metadata
        metadata_path = self.model_dir / 'model_metadata.json'
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                self.metadata = json.load(f)
            print(f"✓ Metadata loaded (model type: {self.metadata.get('model_type')})")
    
    def predict(self, X):
        """
        Make predictions on new data
        
        Parameters:
        -----------
        X : pd.DataFrame or np.ndarray
            Feature matrix with same columns/order as training data
        
        Returns:
        --------
        np.ndarray : Predicted step counts
        """
        if isinstance(X, pd.DataFrame):
            # Ensure columns are in correct order
            X = X[self.feature_columns]
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # Make predictions
        predictions = self.model.predict(X_scaled)
        
        # Ensure non-negative
        predictions = np.maximum(predictions, 0)
        
        return predictions
    
    def predict_batch(self, input_file, output_file=None):
        """
        Make batch predictions from CSV file
        
        Parameters:
        -----------
        input_file : str
            Path to CSV with features
        output_file : str, optional
            Path to save predictions CSV
        
        Returns:
        --------
        pd.DataFrame : Predictions with date and predicted steps
        """
        print(f"\nLoading input data: {input_file}")
        X = pd.read_csv(input_file)
        
        print(f"Making predictions ({len(X)} samples)...")
        predictions = self.predict(X)
        
        # Create output dataframe
        output_df = pd.DataFrame({
            'predicted_steps': predictions.astype(int)
        })
        
        # Add date if present in input
        if 'date' in X.columns:
            output_df.insert(0, 'date', X['date'])
        
        # Save if output file specified
        if output_file:
            output_df.to_csv(output_file, index=False)
            print(f"✓ Predictions saved: {output_file}")
        
        return output_df
    
    def get_feature_importance(self):
        """Get feature importance from model"""
        if hasattr(self.model, 'feature_importances_'):
            importances = self.model.feature_importances_
            
            importance_df = pd.DataFrame({
                'feature': self.feature_columns,
                'importance': importances
            }).sort_values('importance', ascending=False)
            
            return importance_df
        else:
            print("Model does not have feature_importances_ attribute")
            return None
    
    def print_summary(self):
        """Print model summary"""
        if self.metadata:
            print("\n" + "="*60)
            print("MODEL SUMMARY")
            print("="*60)
            print(f"Model Type: {self.metadata.get('model_type')}")
            print(f"Version: {self.metadata.get('model_version')}")
            print(f"Training Date: {self.metadata.get('training_date')}")
            print(f"Features: {self.metadata.get('features', {}).get('total_count')} total")
            
            perf = self.metadata.get('performance_metrics', {})
            if 'multivariate_model' in perf:
                ml_perf = perf['multivariate_model']
                print(f"\nPerformance Metrics (Test Set):")
                print(f"  RMSE: {ml_perf.get('rmse'):.2f}")
                print(f"  MAE: {ml_perf.get('mae'):.2f}")
                print(f"  R²: {ml_perf.get('r2'):.4f}")
            
            print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='Batch prediction using trained model'
    )
    parser.add_argument(
        '--model-dir',
        default='./output',
        help='Directory containing model artifacts (default: ./output)'
    )
    parser.add_argument(
        '--input',
        required=True,
        help='Input CSV file with features'
    )
    parser.add_argument(
        '--output',
        help='Output CSV file (optional, default: predictions.csv)'
    )
    parser.add_argument(
        '--summary',
        action='store_true',
        help='Print model summary'
    )
    
    args = parser.parse_args()
    
    # Initialize predictor
    predictor = PatientActivityPredictor(model_dir=args.model_dir)
    
    # Print summary if requested
    if args.summary:
        predictor.print_summary()
    
    # Make batch predictions
    output_file = args.output or 'predictions.csv'
    predictions_df = predictor.predict_batch(args.input, output_file)
    
    # Print sample predictions
    print(f"\nSample predictions (first 5 rows):")
    print(predictions_df.head().to_string(index=False))
    
    print(f"\nPrediction statistics:")
    print(f"  Mean: {predictions_df['predicted_steps'].mean():.0f} steps")
    print(f"  Std Dev: {predictions_df['predicted_steps'].std():.0f}")
    print(f"  Min: {predictions_df['predicted_steps'].min():.0f}")
    print(f"  Max: {predictions_df['predicted_steps'].max():.0f}")


if __name__ == '__main__':
    main()
