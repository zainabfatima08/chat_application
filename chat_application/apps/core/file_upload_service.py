import os
from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.utils.text import slugify
from PIL import Image
from io import BytesIO
import logging
import mimetypes
import uuid

logger = logging.getLogger(__name__)


class FileUploadService:

    ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}
    ALLOWED_DOCUMENT_TYPES = {
        'application/pdf',
        'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'text/plain'
    }

    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB

    @staticmethod
    def validate_file(file, file_type='file'):
        if not file:
            return False, 'No file provided'

        if file.size > FileUploadService.MAX_FILE_SIZE:
            return False, f'File size exceeds {FileUploadService.MAX_FILE_SIZE / 1024 / 1024}MB limit'

        mime_type, _ = mimetypes.guess_type(file.name)
        if not mime_type:
            return False, 'Cannot determine file type'

        if file_type == 'image' and mime_type not in FileUploadService.ALLOWED_IMAGE_TYPES:
            return False, 'Invalid image type'
        elif file_type == 'document' and mime_type not in FileUploadService.ALLOWED_DOCUMENT_TYPES:
            return False, 'Invalid document type'

        return True, 'Valid'

    @staticmethod
    def upload_file(file, folder='uploads'):
        try:
            is_valid, message = FileUploadService.validate_file(file)
            if not is_valid:
                return None, message

            filename = FileUploadService._generate_filename(file.name)
            file_path = f'{folder}/{filename}'

            saved_path = default_storage.save(file_path, file)
            logger.info(f"File uploaded: {saved_path}")

            return saved_path, 'File uploaded successfully'

        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            return None, 'Error uploading file'

    @staticmethod
    def upload_image(image_file, folder='images', generate_thumbnail=True):
        try:
            is_valid, message = FileUploadService.validate_file(image_file, 'image')
            if not is_valid:
                return None, None, message

            img = Image.open(image_file)

            width, height = img.size

            filename = FileUploadService._generate_filename(image_file.name)
            image_path = f'{folder}/{filename}'

            img_io = BytesIO()
            img.save(img_io, format=img.format or 'JPEG')
            img_io.seek(0)
            saved_path = default_storage.save(image_path, ContentFile(img_io.read()))

            thumbnail_path = None
            if generate_thumbnail:
                thumbnail_path = FileUploadService._generate_thumbnail(img, folder, filename)

            logger.info(f"Image uploaded: {saved_path}")

            return saved_path, thumbnail_path, 'Image uploaded successfully'

        except Exception as e:
            logger.error(f"Error uploading image: {e}")
            return None, None, 'Error uploading image'

    @staticmethod
    def _generate_filename(original_filename):
        name, ext = os.path.splitext(original_filename)
        name = slugify(name)[:50]

        unique_id = uuid.uuid4().hex[:8]

        return f"{name}_{unique_id}{ext}"

    @staticmethod
    def _generate_thumbnail(image, folder, filename):
        try:
            thumbnail_size = (200, 200)
            image.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)

            name, ext = os.path.splitext(filename)
            thumbnail_filename = f"{name}_thumb{ext}"
            thumbnail_path = f'{folder}/thumbnails/{thumbnail_filename}'

            img_io = BytesIO()
            image.save(img_io, format=image.format or 'JPEG')
            img_io.seek(0)
            saved_path = default_storage.save(thumbnail_path, ContentFile(img_io.read()))

            return saved_path

        except Exception as e:
            logger.error(f"Error generating thumbnail: {e}")
            return None

    @staticmethod
    def delete_file(file_path):
        try:
            if default_storage.exists(file_path):
                default_storage.delete(file_path)
                logger.info(f"File deleted: {file_path}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            return False

    @staticmethod
    def get_file_url(file_path):
        try:
            if default_storage.exists(file_path):
                return default_storage.url(file_path)
            return None
        except Exception as e:
            logger.error(f"Error getting file URL: {e}")
            return None

file_upload_service = FileUploadService()