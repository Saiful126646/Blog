from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import Post, Comment, Category, Tag
from accounts.models import Profile
from .forms import PostForm, CommentForm
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required, user_passes_test
from django.urls import reverse_lazy
from django.db.models import Q
from django.core.paginator import Paginator
from django.contrib import messages

# Helper functions for role-based access
def is_author(user):
    return user.is_authenticated and user.profile.role == 'author'

def is_admin(user):
    return user.is_staff # Django admin flag

def is_post_author(user, post):
    return user.is_authenticated and post.author == user


class PostListView(ListView):
    model = Post
    template_name = 'blog/home.html'  # <app>/<model>_list.html
    context_object_name = 'posts'
    paginate_by = 5

    def get_queryset(self):
        queryset = Post.objects.filter(status='published').select_related('author__profile', 'category').prefetch_related('tags').order_by('-created_at')

        # Search functionality
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(Q(title__icontains=query) | Q(content__icontains=query))
        
        # Category filter
        category_slug = self.kwargs.get('category_slug')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        # Tag filter
        tag_slug = self.kwargs.get('tag_slug')
        if tag_slug:
            queryset = queryset.filter(tags__slug=tag_slug)

        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['tags'] = Tag.objects.all()
        return context


class PostDetailView(DetailView):
    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Increment view count only if not author/admin viewing their own post
        if not self.request.user.is_authenticated or (not is_post_author(self.request.user, obj) and not is_admin(self.request.user)):
            obj.view_count += 1
            obj.save()
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comment_form'] = CommentForm()
        context['comments'] = self.object.comments.select_related('user__profile').order_by('-created_at')
        context['is_liked'] = self.object.likes.filter(pk=self.request.user.id).exists() if self.request.user.is_authenticated else False
        return context


class PostCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'
    success_url = reverse_lazy('author_dashboard')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)
    
    def test_func(self):
        return is_author(self.request.user) or is_admin(self.request.user)


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'

    def get_success_url(self):
        return reverse_lazy('post_detail', kwargs={'slug': self.object.slug})

    def test_func(self):
        post = self.get_object()
        return is_post_author(self.request.user, post) or is_admin(self.request.user)


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('author_dashboard')

    def test_func(self):
        post = self.get_object()
        return is_post_author(self.request.user, post) or is_admin(self.request.user)


@login_required
def add_comment(request, slug):
    post = get_object_or_404(Post, slug=slug)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.user = request.user
            comment.save()
            messages.success(request, "Your comment has been added!")
            return redirect('post_detail', slug=slug)
    messages.error(request, "There was an error adding your comment.")
    return redirect('post_detail', slug=slug)


@login_required
def delete_comment(request, slug, pk):
    comment = get_object_or_404(Comment, pk=pk)
    # Check if user is comment author, post author, or admin
    if request.user == comment.user or is_post_author(request.user, comment.post) or is_admin(request.user):
        comment.delete()
        messages.success(request, "Comment deleted successfully!")
    else:
        messages.error(request, "You don't have permission to delete this comment.")
    return redirect('post_detail', slug=slug)


@login_required
def like_toggle(request, slug):
    post = get_object_or_404(Post, slug=slug)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        messages.info(request, "You unliked this post.")
    else:
        post.likes.add(request.user)
        messages.success(request, "You liked this post!")
    return redirect('post_detail', slug=slug)


class AuthorDashboardView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = Post
    template_name = 'blog/author_dashboard.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        return Post.objects.filter(author=self.request.user).select_related('author__profile', 'category').prefetch_related('tags').order_by('-created_at')
    
    def test_func(self):
        return is_author(self.request.user) or is_admin(self.request.user)


class AuthorProfileView(DetailView):
    model = Profile
    template_name = 'blog/author_profile.html'
    context_object_name = 'author_profile'
    slug_field = 'user__username'
    slug_url_kwarg = 'username'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['author_posts'] = self.object.user.posts.filter(status='published').order_by('-created_at')
        return context

@user_passes_test(is_admin)
def promote_to_author(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if user.profile.role == 'reader':
        user.profile.role = 'author'
        user.profile.save()
        messages.success(request, f"{user.username} has been promoted to Author.")
    else:
        messages.info(request, f"{user.username} is already an Author.")
    return redirect('admin:auth_user_changelist') # Redirect to Django admin user list

