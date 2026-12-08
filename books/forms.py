from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import BookListing, BookRequest, Profile

User = get_user_model()


class StyledFormMixin:
    """Applies consistent CSS classes to form fields."""

    def _apply_widget_classes(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-checkbox')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-input form-select')
            elif isinstance(widget, forms.Textarea):
                widget.attrs.setdefault('class', 'form-input form-textarea')
            elif isinstance(widget, forms.ClearableFileInput):
                widget.attrs.setdefault('class', 'form-input form-file')
            else:
                widget.attrs.setdefault('class', 'form-input')


class UserRegisterForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(required=True, help_text='Academic or personal email address.')
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_widget_classes()
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['first_name'].widget.attrs['placeholder'] = 'First name'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Last name'
        self.fields['email'].widget.attrs['placeholder'] = 'you@university.edu'

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class UserLoginForm(StyledFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_widget_classes()
        self.fields['username'].widget.attrs['placeholder'] = 'Enter username'
        self.fields['password'].widget.attrs['placeholder'] = 'Enter password'


class BookListingForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = BookListing
        fields = [
            'title',
            'author',
            'isbn',
            'edition',
            'category',
            'description',
            'copies_count',
            'availability_status',
            'exchange_type',
            'cover_image',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_widget_classes()
        self.fields['title'].widget.attrs['placeholder'] = 'e.g., Introduction to Algorithms'
        self.fields['author'].widget.attrs['placeholder'] = 'e.g., Thomas H. Cormen'
        self.fields['isbn'].widget.attrs['placeholder'] = 'e.g., 978-0-262-04630-5'
        self.fields['edition'].widget.attrs['placeholder'] = 'e.g., 4th Edition'
        self.fields['description'].widget.attrs['placeholder'] = (
            'Describe condition, highlights/notes, course relevance, and handoff preferences...'
        )


class BookRequestForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = BookRequest
        fields = ['request_type', 'message']
        widgets = {
            'message': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Introduce yourself, mention how long you need the book or what book you offer for swap...',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_widget_classes()


class UserUpdateForm(StyledFormMixin, forms.ModelForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_widget_classes()


class ProfileUpdateForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['avatar', 'bio', 'contact_info']
        widgets = {
            'bio': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Share your department, academic interests, and favorite subjects...',
                }
            ),
            'contact_info': forms.TextInput(
                attrs={'placeholder': 'e.g., CS Block Room 204 / campus-email@uni.edu'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_widget_classes()
