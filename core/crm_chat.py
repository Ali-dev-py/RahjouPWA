"""CRM chat timestamps, bounded union pagination and identity-aware inserts."""
import uuid
import jdatetime
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import connections, transaction
from django.db.models import F, Value, CharField
from .models import Visitreports, Visitmessages, TuaUser
from .income_report import variants, guid, guid_batches
from .visitor_assignment import is_visitor


def stamp():
    now = timezone.localtime()
    return jdatetime.date.fromgregorian(date=now.date()).strftime('%Y/%m/%d'), now.strftime('%H:%M')


def manager_id(request):
    if is_visitor(request.plus_user):
        raise PermissionDenied('این عملیات برای ویزیتور مجاز نیست.')
    try:
        return str(uuid.UUID(str(request.plus_user.gucode))).upper()
    except (ValueError, AttributeError, TypeError):
        raise PermissionDenied('شناسه کاربر معتبر نیست.')


def insert_counter(model, counter, values):
    """Respect either SQL identity or manually numbered updated unmanaged schemas."""
    conn = connections['plus']
    q = conn.ops.quote_name
    table = q(model._meta.db_table)
    column = model._meta.get_field(counter).column
    values = dict(values)
    with transaction.atomic(using='plus'), conn.cursor() as cursor:
        identity = False
        if conn.vendor in ('microsoft', 'mssql'):
            cursor.execute("SELECT COLUMNPROPERTY(OBJECT_ID(%s), %s, 'IsIdentity')", [model._meta.db_table, column])
            identity = bool(cursor.fetchone()[0])
        if not identity:
            lock = ' WITH (TABLOCKX, HOLDLOCK)' if conn.vendor in ('microsoft', 'mssql') else ''
            cursor.execute('SELECT MAX(' + q(column) + ') FROM ' + table + lock)
            values[counter] = (cursor.fetchone()[0] or 0) + 1
        columns = ', '.join(q(model._meta.get_field(key).column) for key in values)
        cursor.execute('INSERT INTO ' + table + ' (' + columns + ') VALUES (' + ', '.join(['%s'] * len(values)) + ')', list(values.values()))


def timeline(customer, page_number):
    reports = Visitreports.objects.using('plus').filter(gcustomerid__in=variants([customer.gcustomerid]))
    messages = Visitmessages.objects.using('plus').filter(gcustomerid__in=variants([customer.gcustomerid]))
    def keys(qs, date, time, pk, kind):
        return qs.order_by().annotate(chat_date=F(date), chat_time=F(time), chat_id=F(pk),
            chat_kind=Value(kind, output_field=CharField())).values('chat_date','chat_time','chat_id','chat_kind')
    union = keys(reports,'visitdate','visittime','gvisitid','report').union(
        keys(messages,'createdat','messagetime','gmessageid','message')).order_by('-chat_date','-chat_time','-chat_id','-chat_kind')
    page = Paginator(union, 30).get_page(page_number)
    rows = list(page.object_list)
    report_map = {r.gvisitid.lower():r for r in reports.filter(gvisitid__in=[r['chat_id'] for r in rows if r['chat_kind']=='report'])}
    message_map = {m.gmessageid.lower():m for m in messages.filter(gmessageid__in=[r['chat_id'] for r in rows if r['chat_kind']=='message'])}
    senders = {}
    for batch in guid_batches({m.gsenderid for m in message_map.values()}):
        senders.update({guid(u.gucode): u.uname for u in TuaUser.objects.using('plus').filter(gucode__in=batch).only('gucode', 'uname')})
    for message in message_map.values():
        message.sender_name = senders.get(guid(message.gsenderid)) or 'کاربر'
    page.object_list = [dict(kind=r['chat_kind'], item=(report_map if r['chat_kind']=='report' else message_map)[r['chat_id'].lower()]) for r in rows]
    return page


def day_notes(visitor, date):
    """Decorate visitor/day notes with batched, case-normalized creator usernames."""
    from .models import Visitnotes
    notes = list(Visitnotes.objects.using('plus').filter(
        notedate=date, gvisitorid__in=variants([visitor.gvisitorid])).order_by('notetime', 'noteid'))
    creators = {}
    for batch in guid_batches({note.gcreatorid for note in notes}):
        creators.update({guid(user.gucode): user.uname for user in
                         TuaUser.objects.using('plus').filter(gucode__in=batch).only('gucode', 'uname')})
    for note in notes:
        note.creator_name = (creators.get(guid(note.gcreatorid)) or '').strip() or 'کاربر'
    return notes
