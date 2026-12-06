from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token


SAMPLE_CSV = b'''InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country
100,A,Apple,2,12/01/2010 08:00:00,10,1,United Kingdom
100,B,Banana,1,12/01/2010 08:00:00,5,1,United Kingdom
101,C,Coffee,3,12/02/2010 09:00:00,20,2,United Kingdom
101,D,Dates,2,12/02/2010 09:00:00,4,2,United Kingdom
'''


class PredictionIntegrityTests(TestCase):
    def setUp(self):
        self.media = TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.media.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.user = get_user_model().objects.create_user(username='analyst', email='analyst@example.com')
        self.other = get_user_model().objects.create_user(username='other', email='other@example.com')
        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {Token.objects.create(user=self.user).key}'

    def upload(self, data=SAMPLE_CSV):
        return self.client.post('/api/datasets/', {
            'file': SimpleUploadedFile('sample.csv', data, content_type='text/csv'),
            'rows_count': '999999', 'columns_count': '999999', 'file_size': '999999',
        })

    def test_upload_uses_measured_metadata_and_checks_ownership(self):
        response = self.upload()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['rows_count'], 4)
        self.assertEqual(response.json()['columns_count'], 8)
        self.assertEqual(response.json()['file_size'], len(SAMPLE_CSV))

        self.client.defaults['HTTP_AUTHORIZATION'] = f'Token {Token.objects.create(user=self.other).key}'
        forbidden = self.client.post('/api/predictions/', {'dataset': response.json()['id']}, content_type='application/json')
        self.assertEqual(forbidden.status_code, 400)
        self.assertIn('dataset', forbidden.json())

    def test_feature_extraction_uses_invoice_average_not_item_average(self):
        from ml.feature_extractor import extract_features_from_csv
        sample_path = Path(self.media.name) / 'sample.csv'
        sample_path.write_bytes(SAMPLE_CSV)
        features = extract_features_from_csv(sample_path)
        self.assertEqual(features['customer_avg_spend'], 68.0)
        self.assertEqual(features['total_items'], 2)

    def test_sample_prediction_matches_latest_invoice_and_is_positive(self):
        upload = self.upload()
        response = self.client.post('/api/predictions/', {'dataset': upload.json()['id']}, content_type='application/json')
        self.assertEqual(response.status_code, 201, response.content)
        result = response.json()
        self.assertEqual(result['actual_value'], '68.00')
        self.assertGreater(float(result['predicted_value']), 0)
        self.assertEqual(result['store_location'], '')

    def test_dataset_path_cannot_be_replaced_and_is_not_exposed(self):
        result = self.upload().json()
        self.assertNotIn('file_path', result)
        response = self.client.patch(f"/api/datasets/{result['id']}/", {'file_path': '/etc/passwd'}, content_type='application/json')
        self.assertEqual(response.status_code, 405)

    def test_invalid_rows_after_preview_are_rejected_without_saved_file(self):
        header, *rows = SAMPLE_CSV.decode().splitlines()
        for invalid in ['NaN', 'inf', 'not-a-number']:
            bad = (header + '\n' + '\n'.join(rows * 4) + '\n102,X,Item,1,12/03/2010,' + invalid + ',1,UK\n').encode()
            self.assertEqual(self.upload(bad).status_code, 400)
        self.assertEqual(list(Path(self.media.name).rglob('*.csv')), [])

    def test_prediction_results_cannot_be_rewritten(self):
        dataset = self.upload().json()['id']
        result = self.client.post('/api/predictions/', {'dataset': dataset, 'actual_value': 9999, 'status': 'failed'}, content_type='application/json')
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()['actual_value'], '68.00')
        response = self.client.patch(f"/api/predictions/{result.json()['id']}/", {'actual_value': 9999}, content_type='application/json')
        self.assertEqual(response.status_code, 405)
