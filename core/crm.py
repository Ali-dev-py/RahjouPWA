"""Bounded audio validation and server-only Gisoo transcription integration."""
import json
import uuid
from urllib import request, error
from django.conf import settings
from django.core.exceptions import ValidationError


class TranscriptionUnavailable(Exception):
    pass


def audio_format(data):
    if data.startswith(b'\x1aE\xdf\xa3'):
        return 'audio/webm', 'webm'
    if data.startswith(b'OggS'):
        return 'audio/ogg', 'ogg'
    if data.startswith(b'RIFF') and data[8:12] == b'WAVE':
        return 'audio/wav', 'wav'
    if len(data) >= 12 and data[4:8] == b'ftyp':
        return 'audio/mp4', 'm4a'
    if data.startswith(b'ID3') or (len(data) > 1 and data[0] == 255 and data[1] & 224 == 224):
        return 'audio/mpeg', 'mp3'
    raise ValidationError('قالب فایل صوتی معتبر نیست؛ از ضبط صدا یا فایل صوتی پشتیبانی‌شده استفاده کنید.')


def validate_audio(upload):
    limit = settings.CRM_AUDIO_MAX_BYTES
    if not upload or upload.size <= 0 or upload.size > limit:
        raise ValidationError('فایل صوتی خالی است یا از سقف ۱۰ مگابایت بیشتر است.')
    data = upload.read(limit + 1)
    if not data or len(data) > limit:
        raise ValidationError('حجم فایل صوتی مجاز نیست.')
    audio_format(data)
    return data


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # Never forward the API credential to a redirected host.


def transcribe(data):
    if not data or len(data) > settings.CRM_AUDIO_MAX_BYTES:
        raise ValidationError("حجم فایل صوتی ذخیره‌شده مجاز نیست.")
    key = settings.GISOO_API_KEY
    if not key:
        raise TranscriptionUnavailable('سرویس تبدیل صدا هنوز پیکربندی نشده است؛ صدای شما محفوظ است.')
    endpoint = settings.GISOO_TRANSCRIPTION_URL
    if endpoint not in ('https://gisoo.pro/api/v1/audio/transcriptions',
                        'https://ir.gisoo.pro/api/v1/audio/transcriptions'):
        raise TranscriptionUnavailable('پیکربندی سرویس تبدیل صدا معتبر نیست.')
    mime, ext = audio_format(data)
    boundary = 'rahjou-' + uuid.uuid4().hex
    parts = []
    for name, value in (('model', 'scribe-v2'), ('language', 'fa'), ('response_format', 'json')):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="visit.{ext}"\r\nContent-Type: {mime}\r\n\r\n'.encode())
    parts.extend((bytes(data), f'\r\n--{boundary}--\r\n'.encode()))
    req = request.Request(endpoint, data=b''.join(parts), method='POST', headers={
        'Authorization': 'Bearer ' + key,
        'Content-Type': 'multipart/form-data; boundary=' + boundary,
        'Accept': 'application/json',
    })
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=90) as response:
            result = json.loads(response.read(2 * 1024 * 1024 + 1))
        text = result.get('text') if isinstance(result, dict) else None
        if not isinstance(text, str) or not text.strip() or len(text) > 200000:
            raise ValueError('Invalid transcript')
        return text.strip()
    except (error.URLError, OSError, ValueError, UnicodeError) as exc:
        # No API body, key, customer name or audio is included in errors/logs.
        raise TranscriptionUnavailable('تبدیل صدا انجام نشد؛ فایل محفوظ است و می‌توانید دوباره تلاش کنید.') from None
