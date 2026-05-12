from django import forms
from .models import ModelFile

class ModelFileForm(forms.ModelForm):
    class Meta:
        model = ModelFile
        fields = ['name', 'description', 'model_file']

