from django.contrib import admin
from qa_blog.models import BlogCategory, BlogEntry

class BlogAdmin(admin.ModelAdmin):
	exclude = ['posted']
	prepopulated_fields = {'slug': ('title',)}

admin.site.register(BlogCategory)
admin.site.register(BlogEntry)
