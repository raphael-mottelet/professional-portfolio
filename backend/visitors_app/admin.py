from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Max, OuterRef, Q, Subquery
from django.db.models.functions import TruncDate
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone

from .models import BlockedAddress, TrafficDashboard, TrafficEvent
from .network import get_client_ip

PARIS = ZoneInfo('Europe/Paris')
PERIODS = [(1, "Aujourd'hui"), (7, '7 jours'), (30, '30 jours'), (90, '90 jours')]
VIEW, CLICK, ROBOT = Q(kind=TrafficEvent.VIEW), Q(kind=TrafficEvent.CLICK), Q(kind=TrafficEvent.ROBOT)


def block(request, addresses):
    """Bloque des adresses, sauf celle de l'administrateur qui clique."""
    own = get_client_ip(request)
    for ip in addresses:
        if ip == own:
            messages.warning(request, f'{ip} est votre propre adresse : elle n\'a pas été bloquée.')
            continue
        BlockedAddress.objects.update_or_create(ip=ip, defaults={'automatic': False, 'reason': "Bloquée depuis l'administration", 'until': None})
        messages.success(request, f'{ip} est maintenant bloquée.')


@admin.register(TrafficDashboard)
class TrafficDashboardAdmin(admin.ModelAdmin):
    """Page de synthèse, à la place de la liste habituelle."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        return [path('bloquer/', self.admin_site.admin_view(self.block_view), name='visitors_app_block')] + super().get_urls()

    def block_view(self, request):
        if request.method != 'POST' or not request.user.has_perm('visitors_app.add_blockedaddress'):
            raise PermissionDenied
        block(request, [request.POST.get('ip', '')] if TrafficEvent.objects.filter(ip=request.POST.get('ip') or None).exists() else [])
        return HttpResponseRedirect(f"{reverse('admin:visitors_app_trafficdashboard_changelist')}?jours={self.get_days(request.POST)}")

    @staticmethod
    def get_days(data):
        try:
            days = int(data.get('jours', 7))
        except ValueError:
            days = 7
        return days if days in dict(PERIODS) else 7

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_permission(request):
            raise PermissionDenied
        days = self.get_days(request.GET)
        today = timezone.now().astimezone(PARIS).date()
        first = today - timedelta(days=days - 1)
        events = TrafficEvent.objects.filter(created__gte=datetime.combine(first, time.min, PARIS))

        totals = events.aggregate(views=Count('id', VIEW), clicks=Count('id', CLICK), robots=Count('id', ROBOT))
        visitors = events.exclude(ROBOT).values('ip', 'user_agent').distinct().count()
        per_day = {row['day']: row for row in events.annotate(day=TruncDate('created', tzinfo=PARIS)).values('day').order_by('day').annotate(
            views=Count('id', VIEW), clicks=Count('id', CLICK))}
        dates = [first + timedelta(days=i) for i in range(days)]
        latest = events.filter(ip=OuterRef('ip')).order_by('-created').values('device')[:1]
        addresses = list(events.values('ip').annotate(
            views=Count('id', VIEW), clicks=Count('id', CLICK), robots=Count('id', ROBOT), last=Max('created'), device=Subquery(latest)).order_by('-last')[:50])
        blocked = {b.ip for b in BlockedAddress.objects.filter(Q(until=None) | Q(until__gt=timezone.now()))}
        for address in addresses:
            address['blocked'] = address['ip'] in blocked
        return TemplateResponse(request, 'admin/visitors_app/dashboard.html', {
            **self.admin_site.each_context(request),
            'title': 'Trafic du site',
            'opts': self.model._meta,
            'periods': PERIODS,
            'days': days,
            'tiles': [('Pages vues', totals['views']), ('Visiteurs', visitors), ('Clics', totals['clicks']), ('Robots refusés', totals['robots'])],
            'charts': [self.chart(dates, per_day, key, title, unit) for key, title, unit in (('views', 'Pages vues par jour', 'vue'), ('clicks', 'Clics par jour', 'clic'))],
            'pages': self.share(events.filter(VIEW).values('path').annotate(total=Count('id')).order_by('-total', 'path')[:10], 'path'),
            'elements': self.share(events.filter(CLICK).values('element', 'category').annotate(total=Count('id')).order_by('-total', 'element')[:15], 'element'),
            'referrers': self.share(events.filter(VIEW).exclude(referrer='').values('referrer').annotate(total=Count('id')).order_by('-total')[:10], 'referrer'),
            'addresses': addresses,
            'recent': events[:30],
            'retention': settings.LOG_RETENTION_DAYS,
            'paris': PARIS,
        })

    @staticmethod
    def share(rows, key):
        rows = list(rows)
        largest = max((row['total'] for row in rows), default=1)
        return [{'label': row[key] or '(sans nom)', 'category': row.get('category', ''), 'total': row['total'], 'width': round(100 * row['total'] / largest, 1)} for row in rows]

    @staticmethod
    def chart(dates, per_day, key, title, unit):
        values = [per_day.get(date, {}).get(key, 0) for date in dates]
        largest = max(values) or 1
        # Graduation ronde, au-dessus du maximum.
        step = next(s * 10 ** p for p in range(9) for s in (1, 2, 5) if s * 10 ** p * 2 >= largest)
        top = step * 2
        every = max(1, -(-len(dates) // 8))
        bars = [{
            'height': round(100 * value / top, 2), 'value': value, 'date': date, 'unit': f'{unit}{"s" if value > 1 else ""}',
            'tick': date.strftime('%d/%m') if i % every == 0 else '', 'peak': value and value == largest and i == values.index(largest),
        } for i, (date, value) in enumerate(zip(dates, values))]
        return {'title': title, 'bars': bars, 'top': top, 'middle': step, 'empty': not any(values)}


@admin.register(TrafficEvent)
class TrafficEventAdmin(admin.ModelAdmin):
    list_display = ['created', 'kind', 'ip', 'path', 'element', 'category', 'device', 'referrer']
    list_filter = ['kind', 'created', 'category', 'device']
    search_fields = ['ip', 'element', 'path', 'referrer', 'user_agent']
    date_hierarchy = 'created'
    actions = ['block_addresses']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.action(description='Bloquer les adresses IP sélectionnées')
    def block_addresses(self, request, queryset):
        block(request, set(queryset.values_list('ip', flat=True)))


@admin.register(BlockedAddress)
class BlockedAddressAdmin(admin.ModelAdmin):
    list_display = ['ip', 'reason', 'automatic', 'created', 'until']
    list_filter = ['automatic']
    search_fields = ['ip', 'reason']
