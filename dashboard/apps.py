from django.apps import AppConfig


class DashboardConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dashboard'

    def ready(self):
        from django.db.models.signals import post_save, post_delete
        from applications.models import Application
        from members.models import MemberProfile
        from events.models import Event
        from .context_processors import invalidate_global_stats_cache

        for model_cls in (Application, MemberProfile, Event):
            post_save.connect(invalidate_global_stats_cache, sender=model_cls, dispatch_uid=f"inv_stats_save_{model_cls.__name__}")
            post_delete.connect(invalidate_global_stats_cache, sender=model_cls, dispatch_uid=f"inv_stats_del_{model_cls.__name__}")
