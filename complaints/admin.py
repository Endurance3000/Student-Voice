from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Complaint, StatusHistory, IdentityRevealLog

admin.site.register(Complaint)
admin.site.register(StatusHistory)
admin.site.register(IdentityRevealLog)