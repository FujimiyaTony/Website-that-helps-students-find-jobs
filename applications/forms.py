from django import forms

from jobs.models import Job

from .models import JobAlert


class JobAlertForm(forms.ModelForm):
    class Meta:
        model = JobAlert
        fields = ['name', 'keyword', 'location', 'job_type', 'email_enabled']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-300 px-4 py-3',
                'placeholder': 'Ví dụ: Thực tập Python ở Kiên Giang',
            }),
            'keyword': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-300 px-4 py-3',
                'placeholder': 'Vị trí, kỹ năng hoặc công ty',
            }),
            'location': forms.TextInput(attrs={
                'class': 'w-full rounded-xl border border-slate-300 px-4 py-3',
                'placeholder': 'Ví dụ: Kiên Giang',
            }),
            'job_type': forms.Select(attrs={
                'class': 'w-full rounded-xl border border-slate-300 px-4 py-3',
            }),
            'email_enabled': forms.CheckboxInput(attrs={
                'class': 'h-4 w-4 rounded border-slate-300 text-blue-700',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['job_type'].choices = [('', 'Tất cả hình thức'), *Job.JOB_TYPE_CHOICES]
        self.fields['email_enabled'].label = 'Gửi email khi có tin phù hợp'

    def clean(self):
        cleaned_data = super().clean()
        if not any((
            cleaned_data.get('keyword'),
            cleaned_data.get('location'),
            cleaned_data.get('job_type'),
        )):
            raise forms.ValidationError('Hãy nhập ít nhất một tiêu chí tìm việc.')
        return cleaned_data
