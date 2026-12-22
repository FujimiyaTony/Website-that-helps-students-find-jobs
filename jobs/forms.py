from datetime import date

from django import forms

from accounts.models import sync_skill_tags
from .models import Job

INPUT_CLASS = 'w-full px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-700'

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'description', 'requirements', 'benefits', 'location', 'job_type', 'salary_min', 'salary_max', 'slots', 'skills_required', 'deadline']
        widgets = {
            'title': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Vị trí tuyển dụng'}),
            'description': forms.Textarea(attrs={'class': INPUT_CLASS, 'rows': 5, 'placeholder': 'Mô tả công việc...'}),
            'requirements': forms.Textarea(attrs={'class': INPUT_CLASS, 'rows': 4, 'placeholder': 'Yêu cầu ứng viên...'}),
            'benefits': forms.Textarea(attrs={'class': INPUT_CLASS, 'rows': 3, 'placeholder': 'Quyền lợi, phúc lợi...'}),
            'location': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Hà Nội, Hồ Chí Minh, ...'}),
            'job_type': forms.Select(attrs={'class': INPUT_CLASS}),
            'salary_min': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': '10000000'}),
            'salary_max': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': '20000000'}),
            'slots': forms.NumberInput(attrs={'class': INPUT_CLASS, 'min': 1}),
            'skills_required': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Python, Django, SQL, ...'}),
            'deadline': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        salary_min = cleaned_data.get('salary_min')
        salary_max = cleaned_data.get('salary_max')
        slots = cleaned_data.get('slots')
        deadline = cleaned_data.get('deadline')

        if salary_min is not None and salary_min < 0:
            self.add_error('salary_min', 'Lương tối thiểu không được âm.')
        if salary_max is not None and salary_max < 0:
            self.add_error('salary_max', 'Lương tối đa không được âm.')
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            self.add_error('salary_max', 'Lương tối đa phải lớn hơn hoặc bằng lương tối thiểu.')
        if slots is not None and slots < 1:
            self.add_error('slots', 'Số lượng tuyển phải lớn hơn 0.')
        if deadline and deadline < date.today():
            self.add_error('deadline', 'Hạn nộp không được nằm trong quá khứ.')

        return cleaned_data

    def save(self, commit=True):
        job = super().save(commit=commit)
        if commit:
            sync_skill_tags(job, job.skills_required)
        return job
