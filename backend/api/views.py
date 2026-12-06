"""
Django REST Framework Views for Retail Basket Value Prediction System

This module contains all API view functions and viewsets for:
- User authentication (register, login, logout)
- User profile management (profile, API keys, notifications)
- Dataset management (upload, list, delete)
- Prediction operations (create, list, retrieve, download)
- Metrics calculation (RMSE, MAE, R², trends)
- Explainability (feature importance analysis)
- Visualization data (scatter plots, error distributions, category analysis)

All views enforce user authentication and data isolation.
Metrics are calculated in real-time from database - no dummy data.
Predictions use deterministic algorithms - no Math.random() anywhere.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import ValidationError
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import get_user_model
from .models import Dataset, Prediction, ModelMetrics, NotificationSettings, PredictionFeatures
from .serializers import (
    UserSerializer, UserRegistrationSerializer, UserLoginSerializer,
    DatasetSerializer, PredictionSerializer, ModelMetricsSerializer,
    NotificationSettingsSerializer
)
import os
import requests
import logging
from django.conf import settings
from .dataset_storage import delete_dataset_file, dataset_local_path, store_dataset

# Configure logging
logger = logging.getLogger(__name__)

import uuid
import numpy as np

User = get_user_model()

# Health Check Endpoint
# Simple endpoint to verify backend is running
# Used by Docker, AWS ELB, monitoring tools
# Returns 200 OK with service status
# CSRF exempt because it's a public health check endpoint
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

@api_view(['GET'])
@permission_classes([AllowAny])
@csrf_exempt
def health_check(request):
    """
    Health check endpoint for monitoring and load balancers.
    Returns service status and basic system info.
    """
    from django.db import connection
    
    # Check database connection
    db_status = "healthy"
    try:
        connection.ensure_connection()
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    return Response({
        'status': 'ok',
        'service': 'Retail Basket Value Prediction API',
        'database': db_status,
        'version': '1.0.0'
    }, status=status.HTTP_200_OK)

# User Registration Endpoint
# Creates new user account with hashed password
# Validates password strength and email uniqueness
# Returns authentication token immediately after registration
@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        from django.db import IntegrityError
        try:
            user = serializer.save()
        except IntegrityError:
            return Response({'email': ['An account with this email already exists.']}, status=status.HTTP_400_BAD_REQUEST)
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'message': 'User registered successfully',
            'token': token.key,
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# User Login Endpoint
# Authenticates user with email and password
# Creates session and returns authentication token
# Token must be included in Authorization header for protected endpoints
@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    serializer = UserLoginSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        matched_user = User.objects.filter(email__iexact=email.strip()).first()
        user = authenticate(request, username=matched_user.username, password=password) if matched_user else None

        if user:
            login(request, user)
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                'message': 'Login successful',
                'token': token.key,
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        
        return Response({
            'error': 'Invalid email or password'
        }, status=status.HTTP_401_UNAUTHORIZED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# User Logout Endpoint
# Destroys user session and clears authentication cookies
# Requires valid authentication token
# Frontend should remove token from localStorage after calling this
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    """
    Logout authenticated user
    Destroys user session and clears authentication cookies
    """
    Token.objects.filter(user=request.user).delete()
    logout(request)
    return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)


# User Profile Management Endpoint
# GET: Returns current user data (name, email, role, etc.)
# PUT: Updates user profile fields (partial updates allowed)
# Used by Settings page for profile editing
@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    """
    Retrieve or update user profile information
    GET: Returns current user data, PUT: Updates user profile fields
    """
    if request.method == 'GET':
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# API Key Generation Endpoint
# Creates unique API key for external integrations
# Format: ro_live_<28_hex_chars> for consistency
# Old key is invalidated when new one is generated
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_api_key(request):
    """
    Generate new API key for authenticated user
    Creates unique API key with 'ro_live_' prefix for external integrations
    """
    user = request.user
    user.api_key = f"ro_live_{uuid.uuid4().hex[:28]}"
    user.save()
    return Response({
        'api_key': user.api_key,
        'message': 'New API key generated successfully'
    })

# Notification Settings Management Endpoint
# GET: Fetch current notification preferences
# PUT: Update which alerts user wants to receive
# Auto-creates settings record if doesn't exist
@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def notification_settings(request):
    """
    Manage user notification preferences
    GET: Fetch current settings, PUT: Update notification preferences
    """
    settings, created = NotificationSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'GET':
        serializer = NotificationSettingsSerializer(settings)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = NotificationSettingsSerializer(settings, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Dataset ViewSet - CRUD Operations for Uploaded Files
# Handles dataset upload, listing, retrieval, and deletion
# Each user can only access their own datasets (data isolation)
# Stores file metadata: name, size, row count, column count
class DatasetViewSet(viewsets.ModelViewSet):
    """
    CRUD operations for dataset management with user isolation.
    Handles actual CSV file uploads and stores them to disk.
    Each user can only access their own datasets.
    """
    serializer_class = DatasetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Filter datasets by current user
        Ensures users can only see their own data
        """
        return Dataset.objects.filter(user=self.request.user)

    def perform_destroy(self, instance):
        # Only files referenced by this user's dataset row are eligible for deletion.
        delete_dataset_file(instance.file_path)
        instance.delete()

    def create(self, request, *args, **kwargs):
        """
        Handle file upload and save dataset metadata.
        Validates CSV structure before saving.
        """
        import os
        from django.conf import settings
        import uuid
        import csv
        import pandas as pd
        
        # Get uploaded file from request
        uploaded_file = request.FILES.get('file')
        
        if not uploaded_file:
            return Response(
                {'error': 'No file uploaded'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate file extension
        if not uploaded_file.name.endswith(('.csv', '.CSV')):
            return Response(
                {'error': 'Invalid file format. Only CSV files are supported.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if uploaded_file.size > 50 * 1024 * 1024:
            return Response({'error': 'CSV file exceeds the 50 MB limit.'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Create uploads directory if it doesn't exist
        upload_dir = os.path.join(settings.MEDIA_ROOT, 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename to avoid conflicts
        file_extension = os.path.splitext(uploaded_file.name)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        # Save file to disk
        try:
            with open(file_path, 'wb+') as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)
        except Exception as e:
            logger.error(f"Failed to save file: {str(e)}")
            return Response(
                {'error': f'Failed to save file: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Validate CSV structure
        try:
            df = pd.read_csv(file_path, encoding='latin1', on_bad_lines='skip', nrows=10)
            
            # Check for required columns
            required_cols = ['InvoiceNo', 'Quantity', 'UnitPrice', 'InvoiceDate']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                # Delete the uploaded file
                os.remove(file_path)
                return Response(
                    {
                        'error': 'Dataset validation failed',
                        'message': f'Missing required columns: {", ".join(missing_cols)}',
                        'required_columns': required_cols,
                        'found_columns': list(df.columns)
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if there's any valid data
            df_clean = df.dropna(subset=['InvoiceNo'])
            df_clean = df_clean[(df_clean['Quantity'] > 0) & (df_clean['UnitPrice'] > 0)]
            
            if len(df_clean) == 0:
                os.remove(file_path)
                return Response(
                    {
                        'error': 'Dataset validation failed',
                        'message': 'No valid data rows found. Please check your data quality.'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            # Delete the uploaded file
            if os.path.exists(file_path):
                os.remove(file_path)
            logger.error(f"CSV validation failed: {str(e)}")
            return Response(
                {
                    'error': 'Dataset validation failed',
                    'message': 'Unable to parse CSV file. Please check file format and encoding.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create dataset record
        with open(file_path, newline='', encoding='latin1') as csv_file:
            row_count = max(0, sum(1 for row in csv.reader(csv_file)) - 1)

        stored_path = file_path
        try:
            if settings.SUPABASE_URL and settings.SUPABASE_STORAGE_SERVICE_KEY:
                object_path = f"{request.user.pk}/{unique_filename}"
                with open(file_path, 'rb') as source:
                    stored_path = store_dataset(source, object_path, file_path)
                os.remove(file_path)

            dataset = Dataset.objects.create(
                user=request.user,
                filename=request.data.get('filename', uploaded_file.name),
                file_path=stored_path,
                file_size=uploaded_file.size,
                rows_count=row_count,
                columns_count=len(df.columns),
                status='uploaded'
            )
        except Exception as e:
            if stored_path.startswith('supabase://'):
                try:
                    delete_dataset_file(stored_path)
                except Exception:
                    logger.exception('Failed to clean up remote dataset after upload error')
            if os.path.exists(file_path):
                os.remove(file_path)
            logger.exception('Failed to persist uploaded dataset')
            return Response(
                {'error': 'Failed to store dataset. Check the backend storage configuration and retry.'},
                status=status.HTTP_502_BAD_GATEWAY if stored_path.startswith('supabase://') else status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        serializer = self.get_serializer(dataset)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

# Prediction ViewSet - CRUD Operations for ML Predictions
# Handles prediction creation, listing, retrieval, deletion, and download
# On creation: generates deterministic store_location and feature data
# Supports date filtering via ?date=YYYY-MM-DD query parameter
# Each user can only access their own predictions
class PredictionViewSet(viewsets.ModelViewSet):
    """
    CRUD operations for prediction management with user isolation.
    On creation, also generates and stores feature data for explainability.
    Supports: list, create, retrieve, destroy, download (custom action).
    """
    serializer_class = PredictionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Filter predictions to only the current authenticated user's records.
        Supports optional ?date=YYYY-MM-DD query param to filter by calendar day.
        Uses indexed columns (user, created_at) for fast queries.
        """
        qs = Prediction.objects.filter(user=self.request.user).select_related('dataset')
        date_str = self.request.query_params.get('date')
        if date_str:
            try:
                from datetime import datetime
                filter_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                qs = qs.filter(created_at__date=filter_date)
            except ValueError:
                pass  # ignore malformed date
        return qs

    def perform_create(self, serializer):
        """
        Create prediction using ML model - NO frontend calculations accepted.
        
        Always uses ML model to generate prediction from dataset CSV file.
        Extracts real features, makes real predictions, calculates real metrics.
        
        If prediction fails, saves record with status='failed' for accurate success rate tracking.
        """
        from ml.model_loader import ml_model
        from ml.feature_extractor import extract_features_from_csv
        import pandas as pd
        
        dataset = serializer.validated_data.get('dataset')
        
        if not dataset:
            raise ValidationError({'dataset': 'Dataset is required for prediction.'})
        
        if not ml_model:
            raise ValidationError({'model': 'ML model is unavailable. Please contact the administrator.'})
        
        # Create prediction record first with 'processing' status
        # Set default values for required fields
        prediction = serializer.save(
            user=self.request.user,
            status='processing',
            predicted_value=0.0,  # Default value
            confidence=0.0  # Default value
        )
        
        try:
            # Extract features from CSV
            logger.info(f"Extracting features from dataset: {dataset.file_path}")
            with dataset_local_path(dataset.file_path) as local_dataset_path:
                features = extract_features_from_csv(local_dataset_path)
                logger.info(f"Features extracted: {features}")
                df = pd.read_csv(local_dataset_path, encoding='latin1', on_bad_lines='skip')
                df = df.dropna(subset=['InvoiceNo'])
                df = df[(df['Quantity'] > 0) & (df['UnitPrice'] > 0)].copy()
                df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], errors='coerce')
                df = df.dropna(subset=['InvoiceDate'])
                latest_invoice = df.groupby('InvoiceNo')['InvoiceDate'].max().idxmax()
                df = df[df['InvoiceNo'] == latest_invoice]
                df['basket_value'] = df['Quantity'] * df['UnitPrice']
                actual_basket_value = df['basket_value'].sum()

            # Make prediction using ML model
            logger.info("Making prediction with XGBoost model...")
            prediction_result = ml_model.predict(features)
            logger.info(f"Prediction result: {prediction_result}")

            # Update prediction with ML model results
            prediction.predicted_value = prediction_result['predicted_value']
            prediction.actual_value = round(float(actual_basket_value), 2)
            prediction.confidence = prediction_result['confidence']
            prediction.is_outlier = prediction_result.get('is_outlier', False)
            prediction.outlier_score = prediction_result.get('outlier_score', 0.0)
            prediction.status = 'completed'
            
            # This dataset has no store identifier; do not invent one.
            prediction.store_location = ''
            
            prediction.save()
            logger.info(f"Prediction completed: {prediction.prediction_id}")
            
            # Store feature data for explainability (normalized values)
            def normalize_feature(value, min_val, max_val):
                """Normalize feature to 0-1 range for explainability"""
                if max_val == min_val:
                    return 0.5
                return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))
            
            feature_data = {
                "Total Items": normalize_feature(features['total_items'], 1, 100),
                "Unique Items": normalize_feature(features['unique_items'], 1, 100),
                "Avg Item Price": normalize_feature(features['avg_item_price'], 0, 50),
                "Max Item Price": normalize_feature(features['max_item_price'], 0, 100),
                "Total Quantity": normalize_feature(features['total_quantity'], 1, 500),
                "Hour of Day": normalize_feature(features['hour_of_day'], 0, 23),
                "Day of Week": normalize_feature(features['day_of_week'], 0, 6),
                "Is Weekend": float(features['is_weekend']),
                "Month": normalize_feature(features['month'], 1, 12),
                "Category Diversity": normalize_feature(features['category_diversity'], 1, 26),
                "Has High Value Item": float(features['has_high_value_item']),
                "Customer Frequency": normalize_feature(features['customer_frequency'], 1, 100),
                "Customer Avg Spend": normalize_feature(features['customer_avg_spend'], 0, 1000),
                "Is Repeat Customer": float(features['is_repeat_customer']),
            }
            
            PredictionFeatures.objects.create(
                prediction=prediction,
                feature_data=feature_data
            )
            
            logger.info(f"Feature data saved for prediction: {prediction.prediction_id}")
            
        except Exception as e:
            # Save prediction with 'failed' status for accurate success rate tracking
            logger.error(f"ML prediction failed: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            # Update prediction status to failed
            prediction.status = 'failed'
            prediction.predicted_value = 0.0  # Default value
            prediction.confidence = 0.0
            prediction.save()
            
            logger.info(f"Prediction marked as failed: {prediction.prediction_id}")
            
            # Re-raise error to return proper error response to frontend
            raise ValidationError({'model': 'Could not generate a reliable prediction for this dataset.'}) from e

    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        """
        Download a single prediction record as a CSV file.
        Ownership is enforced — users can only download their own records.
        Returns a text/csv response that triggers browser file download.
        """
        import csv
        import io
        from django.http import HttpResponse

        prediction = self.get_object()   # raises 404 / 403 automatically

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([
            'prediction_id', 'predicted_value', 'confidence',
            'status', 'created_at', 'dataset_id'
        ])
        writer.writerow([
            prediction.prediction_id,
            str(prediction.predicted_value),
            str(prediction.confidence),
            prediction.status,
            prediction.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            prediction.dataset_id or '',
        ])

        response = HttpResponse(buffer.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = (
            f'attachment; filename="{prediction.prediction_id}.csv"'
        )
        return response

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_trends(request):
    """
    Returns last-7-days basket value trend using real actual values from database.
    
    For each of the last 7 days:
      - Fetch completed predictions with actual values
      - Compute avg predicted_value and avg actual_value
    Days with no predictions return None.
    """
    from datetime import datetime, timedelta, timezone
    from django.db.models import Avg

    today = datetime.now(timezone.utc).date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]

    labels = [d.strftime('%a') for d in days]
    actual = []
    predicted = []

    for day in days:
        day_preds = Prediction.objects.filter(
            user=request.user,
            status='completed',
            created_at__date=day,
            actual_value__isnull=False
        )
        if day_preds.exists():
            avg_pred = float(day_preds.aggregate(Avg('predicted_value'))['predicted_value__avg'])
            avg_actual = float(day_preds.aggregate(Avg('actual_value'))['actual_value__avg'])
            predicted.append(round(avg_pred, 2))
            actual.append(round(avg_actual, 2))
        else:
            predicted.append(None)
            actual.append(None)

    return Response({
        'labels': labels,
        'actual': actual,
        'predicted': predicted,
        'has_data': any(v is not None for v in predicted),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def calculate_metrics(request):
    """
    Returns RMSE, MAE, R² calculated from real ML predictions and actual values.
    
    Uses actual_value field from database (ground truth from CSV).
    All metrics are calculated from real data - NO fake formulas.
    """
    try:
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False  # Only predictions with actual values
        )

        if predictions.count() == 0:
            return Response({
                'rmse': None, 'mae': None, 'r_squared': None,
                'total_predictions': 0,
                'message': 'No predictions with actual values available yet'
            })

        predicted_values = np.array([float(p.predicted_value) for p in predictions])
        actual_values = np.array([float(p.actual_value) for p in predictions])

        # Calculate real metrics
        rmse = np.sqrt(np.mean((predicted_values - actual_values) ** 2))
        mae = np.mean(np.abs(predicted_values - actual_values))
        ss_res = np.sum((actual_values - predicted_values) ** 2)
        ss_tot = np.sum((actual_values - np.mean(actual_values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        latest = predictions.latest('created_at')

        return Response({
            'rmse': round(float(rmse), 2),
            'mae': round(float(mae), 2),
            'r_squared': round(float(r_squared), 4),
            'total_predictions': predictions.count(),
            'last_updated': latest.created_at,
            'model_status': 'Optimal' if float(r_squared) > 0.7 else 'Needs Review',
            'last_trained': latest.created_at,
            'drift_detected': False,
        })
    except Exception as e:
        return Response({
            'error': str(e), 'rmse': None, 'mae': None, 'total_predictions': 0
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def metrics_summary(request):
    """
    Returns current RMSE, MAE, R² metrics summary from real ML predictions.
    Calculates metrics from actual_value field in database.
    """
    try:
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False
        )

        if predictions.count() == 0:
            return Response({
                'rmse': None,
                'mae': None,
                'r2': None,
                'rmse_change': None,
                'mae_change': None,
                'total_predictions': 0,
                'has_data': False,
                'message': 'No predictions with actual values available yet'
            })

        # Calculate metrics from real predictions
        predicted_values = np.array([float(p.predicted_value) for p in predictions])
        actual_values = np.array([float(p.actual_value) for p in predictions])

        rmse = np.sqrt(np.mean((predicted_values - actual_values) ** 2))
        mae = np.mean(np.abs(predicted_values - actual_values))
        
        ss_res = np.sum((actual_values - predicted_values) ** 2)
        ss_tot = np.sum((actual_values - np.mean(actual_values)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        # Calculate trend (compare last 7 days vs previous 7 days)
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        seven_days_ago = now - timedelta(days=7)
        fourteen_days_ago = now - timedelta(days=14)

        recent_preds = predictions.filter(created_at__gte=seven_days_ago)
        previous_preds = predictions.filter(
            created_at__gte=fourteen_days_ago,
            created_at__lt=seven_days_ago
        )

        rmse_change = None
        mae_change = None

        if recent_preds.exists() and previous_preds.exists():
            recent_pred_vals = np.array([float(p.predicted_value) for p in recent_preds])
            recent_actual_vals = np.array([float(p.actual_value) for p in recent_preds])
            recent_rmse = np.sqrt(np.mean((recent_pred_vals - recent_actual_vals) ** 2))
            recent_mae = np.mean(np.abs(recent_pred_vals - recent_actual_vals))

            prev_pred_vals = np.array([float(p.predicted_value) for p in previous_preds])
            prev_actual_vals = np.array([float(p.actual_value) for p in previous_preds])
            prev_rmse = np.sqrt(np.mean((prev_pred_vals - prev_actual_vals) ** 2))
            prev_mae = np.mean(np.abs(prev_pred_vals - prev_actual_vals))

            if prev_rmse > 0:
                rmse_change = round(((recent_rmse - prev_rmse) / prev_rmse) * 100, 1)
            if prev_mae > 0:
                mae_change = round(((recent_mae - prev_mae) / prev_mae) * 100, 1)

        return Response({
            'rmse': round(float(rmse), 2),
            'mae': round(float(mae), 2),
            'r2': round(float(r2), 4),
            'rmse_change': rmse_change,
            'mae_change': mae_change,
            'total_predictions': predictions.count(),
            'has_data': True
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def metrics_timeseries(request):
    """
    Returns RMSE and MAE time series data using real actual values.
    Supports query param: ?range=today|7days|30days
    
    For 'today': Groups by hour (last 24 hours)
    For '7days' and '30days': Groups by day
    """
    try:
        from datetime import datetime, timedelta, timezone
        from django.db.models import Avg

        range_param = request.GET.get('range', '30days')
        
        # Determine number of days
        if range_param == 'today':
            num_days = 1
        elif range_param == '7days':
            num_days = 7
        else:
            num_days = 30

        today = datetime.now(timezone.utc).date()
        days = [today - timedelta(days=i) for i in range(num_days - 1, -1, -1)]

        # Format labels based on range
        if range_param == 'today':
            # For today, just show the date (we group all predictions from today)
            labels = [d.strftime('%m-%d') for d in days]
        else:
            labels = [d.strftime('%m-%d') for d in days]
        
        rmse_values = []
        mae_values = []

        for day in days:
            day_preds = Prediction.objects.filter(
                user=request.user,
                status='completed',
                created_at__date=day,
                actual_value__isnull=False
            )

            if day_preds.exists():
                predicted_vals = np.array([float(p.predicted_value) for p in day_preds])
                actual_vals = np.array([float(p.actual_value) for p in day_preds])

                rmse = np.sqrt(np.mean((predicted_vals - actual_vals) ** 2))
                mae = np.mean(np.abs(predicted_vals - actual_vals))

                rmse_values.append(round(float(rmse), 2))
                mae_values.append(round(float(mae), 2))
            else:
                rmse_values.append(None)
                mae_values.append(None)

        return Response({
            'labels': labels,
            'rmse': rmse_values,
            'mae': mae_values,
            'range': range_param,
            'has_data': any(v is not None for v in rmse_values)
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def metrics_snapshots(request):
    """
    Returns best and worst performing prediction instances using real actual values.
    """
    try:
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False
        )

        if predictions.count() == 0:
            return Response({
                'best': None,
                'worst': None,
                'has_data': False,
                'message': 'No predictions with actual values available yet'
            })

        # Calculate error for each prediction
        pred_errors = []
        for pred in predictions:
            predicted = float(pred.predicted_value)
            actual = float(pred.actual_value)
            error = abs(predicted - actual)
            pred_errors.append({
                'prediction': pred,
                'error': error,
                'error_signed': predicted - actual
            })

        # Find best (minimum error) and worst (maximum error)
        best = min(pred_errors, key=lambda x: x['error'])
        worst = max(pred_errors, key=lambda x: x['error'])

        return Response({
            'best': {
                'prediction_id': best['prediction'].prediction_id,
                'predicted_value': str(best['prediction'].predicted_value),
                'error': round(best['error_signed'], 2),
                'store_location': best['prediction'].store_location,
                'created_at': best['prediction'].created_at
            },
            'worst': {
                'prediction_id': worst['prediction'].prediction_id,
                'predicted_value': str(worst['prediction'].predicted_value),
                'error': round(worst['error_signed'], 2),
                'store_location': worst['prediction'].store_location,
                'created_at': worst['prediction'].created_at
            },
            'has_data': True
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_explainability(request, prediction_id):
    """
    Returns normalized input values recorded for a specific prediction.

    Algorithm:
    1. Fetch the Prediction record (must belong to current user).
    2. Load the associated PredictionFeatures.feature_data (JSON dict of
       raw feature values in [0, 1] range stored at prediction creation time).
    3. Classify each feature into a category based on its value:
         - High level: value >= 0.70
         - Mid level : 0.40 <= value < 0.70
         - Low level : value < 0.40
    4. Sort features by value descending so the UI renders them ranked.
    5. Return prediction metadata + ranked feature list.

    This is deterministic — same prediction always returns same features.
    No random values are used here.
    """
    try:
        # Ownership check — users can only explain their own predictions
        prediction = Prediction.objects.get(
            prediction_id=prediction_id,
            user=request.user
        )
    except Prediction.DoesNotExist:
        return Response(
            {'error': 'Prediction not found or access denied.'},
            status=status.HTTP_404_NOT_FOUND
        )

    # Fetch stored feature data
    try:
        pf = PredictionFeatures.objects.get(prediction=prediction)
        raw_features = pf.feature_data
    except PredictionFeatures.DoesNotExist:
        return Response(
            {'error': 'No feature data available for this prediction. '
                      'Re-run the prediction to generate explainability data.'},
            status=status.HTTP_404_NOT_FOUND
        )

    def classify(value):
        """Group recorded normalized input values for display."""
        if value >= 0.70:
            return 'High level'
        elif value >= 0.40:
            return 'Mid level'
        return 'Low level'

    # Build ranked feature list
    features = sorted(
        [
            {
                'name': name,
                'value': round(float(val), 4),
                'category': classify(float(val)),
            }
            for name, val in raw_features.items()
        ],
        key=lambda x: x['value'],
        reverse=True
    )

    # Describe the highest input level without implying model attribution.
    top = features[0] if features else None
    insight = (
        f"'{top['name']}' has the highest normalized input value ({top['value']}). "
        "This is not a model contribution score."
        if top else "No recorded features available."
    )

    return Response({
        'prediction_id':    prediction.prediction_id,
        'predicted_value':  str(prediction.predicted_value),
        'confidence':       str(prediction.confidence),
        'status':           prediction.status,
        'created_at':       prediction.created_at,
        'features':         features,
        'top_feature':      top['name'] if top else None,
        'insight':          insight,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def visualization_scatter(request):
    """
    Returns actual vs predicted values for scatter plot using real data.
    """
    try:
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False
        ).order_by('-created_at')[:100]  # Last 100 predictions

        if predictions.count() == 0:
            return Response({
                'actual': [],
                'predicted': [],
                'has_data': False,
                'message': 'No predictions with actual values available yet'
            })

        actual_values = []
        predicted_values = []

        for pred in predictions:
            predicted = float(pred.predicted_value)
            actual = float(pred.actual_value)
            
            predicted_values.append(round(predicted, 2))
            actual_values.append(round(actual, 2))

        return Response({
            'actual': actual_values,
            'predicted': predicted_values,
            'has_data': True,
            'count': len(actual_values)
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def visualization_error_distribution(request):
    """
    Returns error distribution for histogram using real actual values.
    Error = Actual - Predicted
    """
    try:
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False
        )

        if predictions.count() == 0:
            return Response({
                'errors': [],
                'has_data': False,
                'message': 'No predictions with actual values available yet'
            })

        errors = []
        for pred in predictions:
            predicted = float(pred.predicted_value)
            actual = float(pred.actual_value)
            error = actual - predicted
            errors.append(round(error, 2))

        return Response({
            'errors': errors,
            'has_data': True,
            'count': len(errors),
            'mean_error': round(float(np.mean(errors)), 2),
            'std_error': round(float(np.std(errors)), 2)
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def visualization_category_analysis(request):
    """
    Returns RMSE, MAE, and volume grouped by the uploaded dataset.
    """
    try:
        from django.db.models import Count
        
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False
        )

        if predictions.count() == 0:
            return Response({
                'categories': [],
                'rmse': [],
                'mae': [],
                'volume': [],
                'has_data': False,
                'message': 'No predictions with actual values available yet'
            })

        categories_data = predictions.values('dataset_id', 'dataset__filename').annotate(
            count=Count('id')
        ).order_by('-count')[:6]

        categories = []
        rmse_values = []
        mae_values = []
        volumes = []

        for cat_data in categories_data:
            dataset_id = cat_data['dataset_id']
            cat_preds = predictions.filter(dataset_id=dataset_id)
            
            predicted_vals = np.array([float(p.predicted_value) for p in cat_preds])
            actual_vals = np.array([float(p.actual_value) for p in cat_preds])
            
            rmse = np.sqrt(np.mean((predicted_vals - actual_vals) ** 2))
            mae = np.mean(np.abs(predicted_vals - actual_vals))
            
            categories.append(cat_data['dataset__filename'] or 'Deleted dataset')
            rmse_values.append(round(float(rmse), 2))
            mae_values.append(round(float(mae), 2))
            volumes.append(cat_data['count'])

        return Response({
            'categories': categories,
            'rmse': rmse_values,
            'mae': mae_values,
            'volume': volumes,
            'has_data': True
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def visualization_summary(request):
    """
    Returns summary statistics for visualization page using real actual values.
    Calculates R², bias, and outlier score from real data.
    """
    try:
        predictions = Prediction.objects.filter(
            user=request.user,
            status='completed',
            actual_value__isnull=False
        )

        if predictions.count() == 0:
            return Response({
                'r2': None,
                'bias': None,
                'outlier_score': None,
                'has_data': False,
                'message': 'No predictions with actual values available yet'
            })

        predicted_values = np.array([float(p.predicted_value) for p in predictions])
        actual_values = np.array([float(p.actual_value) for p in predictions])

        # Calculate R²
        ss_res = np.sum((actual_values - predicted_values) ** 2)
        ss_tot = np.sum((actual_values - np.mean(actual_values)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        # Calculate bias (mean error)
        bias = np.mean(predicted_values - actual_values)

        # Calculate outlier score using IQR method
        errors = np.abs(predicted_values - actual_values)
        q1 = np.percentile(errors, 25)
        q3 = np.percentile(errors, 75)
        iqr = q3 - q1
        outlier_threshold = q3 + 1.5 * iqr
        outlier_count = np.sum(errors > outlier_threshold)
        outlier_score = (outlier_count / len(errors)) * 100 if len(errors) > 0 else 0

        return Response({
            'r2': round(float(r2), 4),
            'bias': round(float(bias), 2),
            'outlier_score': round(float(outlier_score), 2),
            'has_data': True,
            'total_predictions': predictions.count()
        })

    except Exception as e:
        return Response({
            'error': str(e),
            'has_data': False
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


"""
Monitoring module removed completely
No dependency remains in system
"""


# Forgot Password API View
@api_view(['POST'])
@permission_classes([AllowAny])
def forgot_password(request):
    """Email a one-hour, one-use link without revealing registered addresses."""
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode
    from urllib.parse import urlencode
    from html import escape

    email = str(request.data.get('email') or '').strip()
    if not email:
        return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

    sender = os.getenv('BREVO_EMAIL')
    api_key = os.getenv('BREVO_API_KEY')
    if not sender or not api_key:
        logger.error('Password reset email service is not configured')
        return Response({'error': 'Password reset is temporarily unavailable.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:3000').rstrip('/')
        link = f"{frontend_url}/reset-password?{urlencode({'uid': uid, 'token': token})}"
        name = escape(user.get_full_name() or user.username)
        message = {
            'sender': {'name': 'Retail Basket Predictor', 'email': sender},
            'to': [{'email': user.email, 'name': user.get_full_name() or user.username}],
            'subject': 'Reset your Retail Basket Predictor password',
            'htmlContent': (
                f'<p>Hello {name},</p><p>Use the link below to set a new password. '
                'It expires in one hour.</p>'
                f'<p><a href="{escape(link, quote=True)}">Reset password</a></p>'
                '<p>If you did not request this, you can ignore this email.</p>'
            ),
        }
        try:
            response = requests.post(
                'https://api.brevo.com/v3/smtp/email',
                headers={'api-key': api_key, 'content-type': 'application/json'},
                json=message,
                timeout=10,
            )
            response.raise_for_status()
        except requests.RequestException:
            logger.exception('Password reset email delivery failed')
            return Response({'error': 'Unable to send a reset email. Please try again.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response({'message': 'If this account exists, a password reset link has been sent.'})


@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password(request):
    """Accept a signed link once and revoke existing API tokens after resetting."""
    from django.contrib.auth.password_validation import validate_password
    from django.contrib.auth.tokens import default_token_generator
    from django.core.exceptions import ValidationError
    from django.db import transaction
    from django.utils.http import urlsafe_base64_decode

    uid = request.data.get('uid')
    token = request.data.get('token')
    password = request.data.get('password')
    if not uid or not token or not password:
        return Response({'error': 'A valid reset link and new password are required.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user_id = urlsafe_base64_decode(uid).decode('utf-8')
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=user_id, is_active=True)
            if not default_token_generator.check_token(user, token):
                return Response({'error': 'This reset link is invalid or has expired.'}, status=status.HTTP_400_BAD_REQUEST)
            try:
                validate_password(password, user)
            except ValidationError as error:
                return Response({'error': ' '.join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)
            user.set_password(password)
            user.save(update_fields=['password'])
            Token.objects.filter(user=user).delete()
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        return Response({'error': 'This reset link is invalid or has expired.'}, status=status.HTTP_400_BAD_REQUEST)

    return Response({'message': 'Password updated. Sign in with your new password.'})
