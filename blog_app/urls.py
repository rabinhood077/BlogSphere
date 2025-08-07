from django.urls import path
from .views import (
    PostListView, PostDetailView, PostCreateView, 
    PostUpdateView, PostDeleteView, CategoryListView,
    CommentCreateView, LikePostView, BookmarkPostView,
    ContactView, NewsletterSubscribeView, AboutView
)
from . import views

urlpatterns = [
    # Home page and post listings
    path('', PostListView.as_view(), name='home'),
    path('search/', PostListView.as_view(), name='search'),
    
    # Post CRUD operations
    path('post/new/', PostCreateView.as_view(), name='post_create'),
    path('<int:year>/<int:month>/<int:day>/<slug:slug>/', 
         PostDetailView.as_view(), name='post_detail'),
    path('<int:year>/<int:month>/<int:day>/<slug:slug>/update/', 
         PostUpdateView.as_view(), name='post_update'),
    path('<int:year>/<int:month>/<int:day>/<slug:slug>/delete/', 
         PostDeleteView.as_view(), name='post_delete'),
    
    # Categories
    path('categories/', CategoryListView.as_view(), name='category_list'),
    path('category/<slug:category_slug>/', PostListView.as_view(), name='category_posts'),


    
    # Comments
    path('<int:year>/<int:month>/<int:day>/<slug:slug>/comment/', 
         CommentCreateView.as_view(), name='add_comment'),
    
    # Likes and Bookmarks
    path('<int:year>/<int:month>/<int:day>/<slug:slug>/like/', 
         LikePostView.as_view(), name='like_post'),
    path('<int:year>/<int:month>/<int:day>/<slug:slug>/bookmark/', 
         BookmarkPostView.as_view(), name='bookmark_post'),
    
    # Contact and Newsletter
    path('contact/', ContactView.as_view(), name='contact'),
    path('subscribe/', NewsletterSubscribeView.as_view(), name='newsletter_subscribe'),
    
    # About page
    path('about/', AboutView.as_view(), name='about'),


    
]