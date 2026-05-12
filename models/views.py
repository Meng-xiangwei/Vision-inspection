from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .forms import ModelFileForm
from .models import ModelFile

@login_required
def upload_model(request):
    if request.method == 'POST':
        form = ModelFileForm(request.POST, request.FILES)
        if form.is_valid():
            model_file = form.save(commit=False)
            model_file.uploaded_by = request.user
            model_file.save()
            return redirect('model_list')
    else:
        form = ModelFileForm()
    return render(request, 'upload_model.html', {'form': form})

@login_required
def edit_model(request, pk):
    model_file = get_object_or_404(ModelFile, pk=pk, uploaded_by=request.user)
    if request.method == 'POST':
        form = ModelFileForm(request.POST, request.FILES, instance=model_file)
        if form.is_valid():
            form.save()
            return redirect('model_list')
    else:
        form = ModelFileForm(instance=model_file)
    return render(request, 'edit_model.html', {'form': form})

@login_required
def delete_model(request, pk):
    model_file = get_object_or_404(ModelFile, pk=pk, uploaded_by=request.user)
    model_file.delete()
    return redirect('model_list')

@login_required
def model_list(request):
    models = ModelFile.objects.filter(uploaded_by=request.user)
    return render(request, 'model_list.html', {'models': models})
