from django import forms

from app.models import *

class UserMf(forms.ModelForm):
    class Meta:
        model=User
        # fields='__all__'
        fields={'username','email','password'}
        help_texts={'username':'','password':''}
        widgets={'password':forms.PasswordInput}



class ProfileMf(forms.ModelForm):
    class Meta:
        model=Profile
        # fields='__all__'
        exclude=['username','email']