from azure.storage.blob import BlobServiceClient
from src.utils.config import settings
from src.utils.helpers import unique_filename

blob_service_client = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)
container_client = blob_service_client.get_container_client(settings.AZURE_STORAGE_CONTAINER_NAME)

async def upload_to_blob(file: bytes, file_name: str)->str:
    """Uploads file to Azure Blob and returns blob URL"""
    unique_name = unique_filename(file_name)
    blob_client = container_client.get_blob_client(unique_name)
    blob_client.upload_blob(file, overwrite=True)
    return blob_client.url

def download_from_blob(file_name:str)->bytes:
    blob_client = container_client.get_blob_client(file_name)
    data = blob_client.download_blob()
    return data.readall()

