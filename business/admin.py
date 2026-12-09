from django.contrib import admin
from .models import Task, Contact, BusinessNote, BusinessListing, BusinessConnection

admin.site.register(Task)
admin.site.register(Contact)
admin.site.register(BusinessNote)
admin.site.register(BusinessListing)
admin.site.register(BusinessConnection)
