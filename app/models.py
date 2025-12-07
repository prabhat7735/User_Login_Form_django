from django.db import models

# Create your models here.
from django.contrib.auth.admin import User

class Profile(models.Model):
    profile=models.ImageField(upload_to='pp')
    username=models.OneToOneField(User,on_delete=models.CASCADE)
    email=models.EmailField()
    address=models.CharField()
     
     
   

