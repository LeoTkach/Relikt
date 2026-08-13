from django import forms

from reviews.models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "text")
        labels = {
            "rating": "Оцінка",
            "text": "Відгук",
        }
        widgets = {
            "rating": forms.NumberInput(
                attrs={"class": "field", "min": 1, "max": 5, "step": 1}
            ),
            "text": forms.Textarea(
                attrs={"class": "field", "rows": 3, "placeholder": "Ваші враження про лот…"}
            ),
        }


class OrderQuantityForm(forms.Form):
    quantity = forms.IntegerField(
        label="Кількість",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "field", "min": 1}),
    )
