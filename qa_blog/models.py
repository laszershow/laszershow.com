"""Database models for the QA blog app."""
from django.db import models
from django.urls import reverse
from taggit.managers import TaggableManager


class BlogCategory(models.Model):
    title = models.CharField(max_length=100, db_index=True)
    slug = models.SlugField(max_length=100, db_index=True)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("view_blog_category", kwargs={"slug": self.slug})


class BlogEntry(models.Model):
    title = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    body = models.TextField()
    posted = models.DateField(db_index=True, auto_now_add=True)
    category = models.ForeignKey("qa_blog.BlogCategory", on_delete=models.CASCADE)
    tags = TaggableManager()

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("view_blog_entry", kwargs={"slug": self.slug})
