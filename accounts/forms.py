from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)

from .models import UserProfile

User = get_user_model()


class ReliktAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Логін",
        widget=forms.TextInput(attrs={"autocomplete": "username", "class": "field"}),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"autocomplete": "current-password", "class": "field"}
        ),
    )


class ReliktRegisterForm(UserCreationForm):
    email = forms.EmailField(
        label="Email",
        required=True,
        widget=forms.EmailInput(attrs={"autocomplete": "email", "class": "field"}),
    )
    first_name = forms.CharField(
        label="Імʼя",
        required=False,
        widget=forms.TextInput(attrs={"class": "field"}),
    )
    last_name = forms.CharField(
        label="Прізвище",
        required=False,
        widget=forms.TextInput(attrs={"class": "field"}),
    )

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "field", "autocomplete": "username"}
        )
        self.fields["password1"].widget.attrs.update(
            {"class": "field", "autocomplete": "new-password"}
        )
        self.fields["password2"].widget.attrs.update(
            {"class": "field", "autocomplete": "new-password"}
        )
        self.fields["username"].label = "Логін"
        self.fields["password1"].label = "Пароль"
        self.fields["password2"].label = "Підтвердження пароля"
        self.fields["password1"].help_text = "Мінімум 8 символів."
        self.fields["password2"].help_text = ""

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(
        label="Імʼя", required=False, widget=forms.TextInput(attrs={"class": "field"})
    )
    last_name = forms.CharField(
        label="Прізвище", required=False, widget=forms.TextInput(attrs={"class": "field"})
    )
    email = forms.EmailField(
        label="Email", required=True, widget=forms.EmailInput(attrs={"class": "field"})
    )

    class Meta:
        model = UserProfile
        fields = (
            "display_name",
            "phone",
            "city",
            "delivery_notes",
            "accent_color",
        )
        labels = {
            "display_name": "Відображуване імʼя",
            "phone": "Телефон",
            "city": "Місто",
            "delivery_notes": "Нотатки доставки",
            "accent_color": "Колір ініціалів",
        }
        widgets = {
            "display_name": forms.TextInput(attrs={"class": "field"}),
            "phone": forms.TextInput(attrs={"class": "field"}),
            "city": forms.TextInput(attrs={"class": "field"}),
            "delivery_notes": forms.Textarea(attrs={"class": "field", "rows": 3}),
            "accent_color": forms.TextInput(attrs={"class": "field", "type": "color"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.fields["first_name"].initial = self.user.first_name
        self.fields["last_name"].initial = self.user.last_name
        self.fields["email"].initial = self.user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        self.user.first_name = self.cleaned_data.get("first_name", "")
        self.user.last_name = self.cleaned_data.get("last_name", "")
        self.user.email = self.cleaned_data["email"]
        if commit:
            self.user.save()
            profile.user = self.user
            profile.save()
        return profile


class ReliktPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("old_password", "new_password1", "new_password2"):
            self.fields[name].widget.attrs.update({"class": "field"})
        self.fields["old_password"].label = "Поточний пароль"
        self.fields["new_password1"].label = "Новий пароль"
        self.fields["new_password2"].label = "Підтвердження"
        self.fields["new_password1"].help_text = "Мінімум 8 символів."
        self.fields["new_password2"].help_text = ""
