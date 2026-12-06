from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.test import SimpleTestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile

from api.dataset_storage import dataset_local_path, delete_dataset_file, store_dataset


class DatasetStorageTests(SimpleTestCase):
    @override_settings(SUPABASE_URL='', SUPABASE_STORAGE_SERVICE_KEY='')
    def test_local_storage_fallback_writes_and_deletes_file(self):
        with TemporaryDirectory() as directory:
            local_path = f'{directory}/dataset.csv'
            upload = SimpleUploadedFile('dataset.csv', b'InvoiceNo,Quantity\n1,2\n')

            stored_path = store_dataset(upload, '1/dataset.csv', local_path)

            self.assertEqual(stored_path, local_path)
            with dataset_local_path(stored_path) as path:
                with open(path, 'rb') as saved:
                    self.assertEqual(saved.read(), b'InvoiceNo,Quantity\n1,2\n')
            delete_dataset_file(stored_path)

    @override_settings(
        SUPABASE_URL='https://retail.example.supabase.co',
        SUPABASE_STORAGE_SERVICE_KEY='server-secret',
        SUPABASE_STORAGE_BUCKET='retail-datasets',
    )
    @patch('api.dataset_storage.requests.post')
    def test_remote_upload_uses_private_bucket_and_user_scoped_path(self, post):
        post.return_value = Mock(status_code=200)
        upload = SimpleUploadedFile('dataset.csv', b'InvoiceNo,Quantity\n1,2\n')

        stored_path = store_dataset(upload, '42/dataset.csv', '/unused/dataset.csv')

        self.assertEqual(stored_path, 'supabase://retail-datasets/42/dataset.csv')
        self.assertEqual(post.call_args.args[0], 'https://retail.example.supabase.co/storage/v1/object/retail-datasets/42/dataset.csv')
        self.assertEqual(post.call_args.kwargs['headers']['Authorization'], 'Bearer server-secret')

    @override_settings(
        SUPABASE_URL='https://retail.example.supabase.co',
        SUPABASE_STORAGE_SERVICE_KEY='server-secret',
    )
    @patch('api.dataset_storage.requests.get')
    def test_remote_dataset_is_downloaded_to_a_temporary_local_path(self, get):
        get.return_value = Mock(content=b'InvoiceNo,Quantity\n1,2\n', raise_for_status=Mock())

        with dataset_local_path('supabase://retail-datasets/42/dataset.csv') as path:
            with open(path, 'rb') as downloaded:
                self.assertEqual(downloaded.read(), b'InvoiceNo,Quantity\n1,2\n')

        get.assert_called_once()

