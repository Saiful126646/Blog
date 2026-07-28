from django.urls import path
from .views import (
    PostListView,
    PostDetailView,
    PostCreateView,
    PostUpdateView,
    PostDeleteView,
    AuthorDashboardView,
    AuthorProfileView,
    add_comment,
    delete_comment,
    like_toggle,
    promote_to_author,
)

urlpatterns = [
    path('', PostListView.as_view(), name='home'),

    # এগুলো আগে
    path('post/new/', PostCreateView.as_view(), name='post_create'),

    path('post/<slug:slug>/edit/', PostUpdateView.as_view(), name='post_update'),

    path('post/<slug:slug>/delete/', PostDeleteView.as_view(), name='post_delete'),

    path('post/<slug:slug>/comment/', add_comment, name='add_comment'),

    path('post/<slug:slug>/comment/<int:pk>/delete/', delete_comment, name='delete_comment'),

    path('post/<slug:slug>/like_toggle/', like_toggle, name='like_toggle'),

    # এটা সবশেষে
    path('post/<slug:slug>/', PostDetailView.as_view(), name='post_detail'),

    path('dashboard/', AuthorDashboardView.as_view(), name='author_dashboard'),
    path('author/<str:username>/', AuthorProfileView.as_view(), name='author_profile'),
    path('admin/promote/<int:user_id>/', promote_to_author, name='promote_to_author'),
    path('category/<slug:category_slug>/', PostListView.as_view(), name='category_posts'),
    path('tag/<slug:tag_slug>/', PostListView.as_view(), name='tag_posts'),
]