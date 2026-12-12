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


SUMMARY_PROMPT = ('متن فارسی ورودی را خلاصه کن. نکات اصلی، تصمیمات، وظایف، مشکلات و اعداد مهم را حفظ کن. '
                  'از تکرار و جزئیات غیرضروری پرهیز کن. چیزی اضافه یا حدس نزن. خروجی فارسی، مختصر و دقیق باشد. در چند کلمه خلاصه کن')


def summarize(transcript):
    if not settings.GISOO_API_KEY:
        raise TranscriptionUnavailable('سرویس خلاصه‌سازی پیکربندی نشده است؛ متن و صدا محفوظ است.')
    body = json.dumps({'model': 'gpt-4o-mini', 'messages': [
        {'role': 'system', 'content': SUMMARY_PROMPT}, {'role': 'user', 'content': transcript}],
        'temperature': 0.2, 'max_tokens': 1000}, ensure_ascii=False).encode('utf-8')
    req = request.Request('https://gisoo.pro/api/v1/chat/completions', data=body, method='POST', headers={
        'Authorization': 'Bearer ' + settings.GISOO_API_KEY, 'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=90) as response:
            result = json.loads(response.read(2 * 1024 * 1024 + 1))
        choice = result['choices'][0]
        text = choice['message']['content']
        if choice.get('finish_reason') == 'length' or not isinstance(text, str) or not text.strip() or len(text.strip()) > 1000:
            raise ValueError('Invalid or oversized summary')
        return text.strip()
    except (error.URLError, OSError, ValueError, UnicodeError, KeyError, IndexError, TypeError):
        raise TranscriptionUnavailable('خلاصه‌سازی انجام نشد؛ صدا و متن محفوظ است. دوباره تلاش کنید.') from None


def audio_root():
    from pathlib import Path
    import os
    root = Path(settings.CRM_AUDIO_ROOT)
    # Do not accidentally create a Windows-named relative directory on Linux.
    if not root.is_absolute() or (os.name != 'nt' and ':' in str(root)):
        raise ValidationError('مسیر ذخیره صدا برای این سرور پیکربندی نشده است.')
    return root.resolve()


def audio_path(value):
    from pathlib import Path
    root = audio_root()
    if not value:
        raise ValidationError('مسیر صدا وجود ندارد.')
    candidate = Path(value)
    candidate = (candidate if candidate.is_absolute() else root / candidate).resolve()
    if candidate == root or not candidate.is_relative_to(root):
        raise ValidationError('مسیر فایل صوتی مجاز نیست.')
    return candidate


def save_audio(data, gvisitid):
    import os
    mime, ext = audio_format(data)
    root = audio_root()
    root.mkdir(parents=True, exist_ok=True)
    destination = root / (str(uuid.UUID(gvisitid)) + '.' + ext)
    if len(str(destination)) > 500:
        raise ValidationError('مسیر ذخیره بیش از حد طولانی است.')
    # Exclusive creation: never replace an existing visit recording.
    created = False
    try:
        with destination.open('xb') as output:
            created = True
            if os.name != 'nt':
                os.chmod(destination, 0o600)
            output.write(data)
    except Exception:
        if created:
            destination.unlink(missing_ok=True)
        raise
    return str(destination), mime


def remove_audio(value):
    try:
        audio_path(value).unlink(missing_ok=True)
    except (OSError, ValidationError):
        pass


def open_audio(value):
    file = audio_path(value).open('rb')
    try:
        import os
        if os.fstat(file.fileno()).st_size > settings.CRM_AUDIO_MAX_BYTES:
            raise ValidationError('حجم فایل صوتی مجاز نیست.')
        return file
    except Exception:
        file.close()
        raise


def read_audio(value):
    with open_audio(value) as file:
        data = file.read(settings.CRM_AUDIO_MAX_BYTES + 1)
    if not data or len(data) > settings.CRM_AUDIO_MAX_BYTES:
        raise ValidationError('حجم فایل صوتی مجاز نیست.')
    audio_format(data)
    return data
