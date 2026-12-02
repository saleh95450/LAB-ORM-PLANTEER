from django import forms
from .models import Plant, Comment

class PlantForm(forms.ModelForm):
    class Meta:
        model = Plant
        fields = ['name', 'scientific_name', 'category', 'countries', 'about', 'used_for', 'image', 'image_url', 'light', 'water', 'is_edible']
        help_texts = {'countries': 'Select the countries this plant is native to. Hold Ctrl (Windows) or Command (Mac) to select more than one.'}
        widgets = {'about': forms.Textarea(attrs={'rows': 4}), 'used_for': forms.Textarea(attrs={'rows': 3})}

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['full_name', 'content']
        widgets = {'full_name': forms.TextInput(attrs={'placeholder': 'Your name'}), 'content': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share a growing tip or ask a question…'})}
