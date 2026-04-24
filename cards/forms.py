from django import forms


class CardImportForm(forms.Form):
    file = forms.FileField()
