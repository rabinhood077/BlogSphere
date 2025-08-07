from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView,TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q
from django.core.paginator import Paginator

from .models import Post, Category, Comment, Like, Bookmark, NewsletterSubscriber, ContactMessage, TeamMember
from .forms import CommentForm, ContactForm, NewsletterForm




class PostListView(ListView):
    model = Post
    template_name = 'blog/home.html'
    context_object_name = 'posts'
    paginate_by = 6
    ordering = ['-publish_date']

    def get_queryset(self):
        queryset = super().get_queryset().filter(status='published')
        
        # Filter by category if provided
        category_slug = self.kwargs.get('category_slug')
        if category_slug:
            category = get_object_or_404(Category, slug=category_slug)
            queryset = queryset.filter(category=category)
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) | 
                Q(content__icontains=search_query) |
                Q(excerpt__icontains=search_query))
        
        return queryset.select_related('author', 'category').prefetch_related('tags')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Featured posts (first 3 published posts)
        context['featured_posts'] = Post.objects.filter(
            status='published'
        ).order_by('-publish_date')[:3]
        
        # Popular posts (most viewed)
        context['popular_posts'] = Post.objects.filter(
            status='published'
        ).order_by('-views')[:5]
        
        # All categories
        context['categories'] = Category.objects.annotate(
            post_count=Count('posts')
        ).order_by('-post_count')
        
        # For search
        context['search_query'] = self.request.GET.get('search', '')
        
        return context


class PostDetailView(DetailView):
    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'

    def get_object(self, queryset=None):
        post = super().get_object(queryset)
        
        # Increment view count if this is a GET request
        if self.request.method == 'GET':
            post.increment_views()
        
        return post

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.object
        
        # Check if user has liked the post
        if self.request.user.is_authenticated:
            context['has_liked'] = Like.objects.filter(
                post=post, 
                user=self.request.user
            ).exists()
            
            # Check if user has bookmarked the post
            context['has_bookmarked'] = Bookmark.objects.filter(
                post=post,
                user=self.request.user
            ).exists()
        
        # Comments for this post
        comments = post.comments.filter(active=True, parent__isnull=True)
        context['comments'] = comments
        
        # Comment form
        context['comment_form'] = CommentForm()
        
        # Related posts (same category)
        context['related_posts'] = Post.objects.filter(
            category=post.category,
            status='published'
        ).exclude(id=post.id)[:3]
        
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    fields = ['title', 'category', 'tags', 'featured_image', 'excerpt', 'content', 'status']
    template_name = 'blog/post_form.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        messages.success(self.request, 'Your post has been created!')
        return reverse_lazy('post_detail', kwargs={
            'year': self.object.publish_date.year,
            'month': self.object.publish_date.month,
            'day': self.object.publish_date.day,
            'slug': self.object.slug
        })


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    fields = ['title', 'category', 'tags', 'featured_image', 'excerpt', 'content', 'status']
    template_name = 'blog/post_form.html'

    def form_valid(self, form):
        form.instance.updated_at = timezone.now()
        return super().form_valid(form)

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def get_success_url(self):
        messages.success(self.request, 'Your post has been updated!')
        return reverse_lazy('post_detail', kwargs={
            'year': self.object.publish_date.year,
            'month': self.object.publish_date.month,
            'day': self.object.publish_date.day,
            'slug': self.object.slug
        })


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('home')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Your post has been deleted!')
        return super().delete(request, *args, **kwargs)


class CategoryListView(ListView):
    model = Category
    template_name = 'blog/category_list.html'
    context_object_name = 'categories'
    
    def get_queryset(self):
        return Category.objects.annotate(
            post_count=Count('posts')
        ).order_by('-post_count')


class CommentCreateView(LoginRequiredMixin, CreateView):
    model = Comment
    form_class = CommentForm
    template_name = 'blog/add_comment.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.post = get_object_or_404(Post, 
            publish_date__year=self.kwargs['year'],
            publish_date__month=self.kwargs['month'],
            publish_date__day=self.kwargs['day'],
            slug=self.kwargs['slug']
        )
        
        # Handle parent comment if provided
        parent_id = self.request.POST.get('parent_id')
        if parent_id:
            form.instance.parent = get_object_or_404(Comment, id=parent_id)
        
        return super().form_valid(form)

    def get_success_url(self):
        messages.success(self.request, 'Your comment has been added!')
        return reverse_lazy('post_detail', kwargs={
            'year': self.object.post.publish_date.year,
            'month': self.object.post.publish_date.month,
            'day': self.object.post.publish_date.day,
            'slug': self.object.post.slug
        })


class LikePostView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        post = get_object_or_404(Post, 
            publish_date__year=self.kwargs['year'],
            publish_date__month=self.kwargs['month'],
            publish_date__day=self.kwargs['day'],
            slug=self.kwargs['slug']
        )
        
        like, created = Like.objects.get_or_create(
            post=post,
            user=request.user
        )
        
        if not created:
            like.delete()
            messages.success(request, 'You unliked the post.')
        else:
            messages.success(request, 'You liked the post!')
        
        return redirect('post_detail', 
            year=post.publish_date.year,
            month=post.publish_date.month,
            day=post.publish_date.day,
            slug=post.slug
        )


class BookmarkPostView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        post = get_object_or_404(Post, 
            publish_date__year=self.kwargs['year'],
            publish_date__month=self.kwargs['month'],
            publish_date__day=self.kwargs['day'],
            slug=self.kwargs['slug']
        )
        
        bookmark, created = Bookmark.objects.get_or_create(
            post=post,
            user=request.user
        )
        
        if not created:
            bookmark.delete()
            messages.success(request, 'Post removed from bookmarks.')
        else:
            messages.success(request, 'Post added to bookmarks!')
        
        return redirect('post_detail', 
            year=post.publish_date.year,
            month=post.publish_date.month,
            day=post.publish_date.day,
            slug=post.slug
        )


class ContactView(CreateView):
    model = ContactMessage
    form_class = ContactForm
    template_name = 'blog/contact.html'
    success_url = reverse_lazy('contact')

    def form_valid(self, form):
        messages.success(self.request, 'Your message has been sent! We will get back to you soon.')
        return super().form_valid(form)


class NewsletterSubscribeView(View):
    def post(self, request, *args, **kwargs):
        form = NewsletterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            subscriber, created = NewsletterSubscriber.objects.get_or_create(
                email=email,
                defaults={'is_active': True}
            )
            
            if not created:
                subscriber.is_active = True
                subscriber.save()
                messages.success(request, 'You have been re-subscribed to our newsletter!')
            else:
                messages.success(request, 'Thank you for subscribing to our newsletter!')
            
            return redirect(request.META.get('HTTP_REFERER', 'home'))
        
        messages.error(request, 'Invalid email address.')
        return redirect(request.META.get('HTTP_REFERER', 'home'))


class AboutView(TemplateView):
    template_name = 'blog/about.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['team_members'] = TeamMember.objects.filter(is_active=True)
        return context