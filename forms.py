from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, EmailField
from wtforms.validators import DataRequired, Length, EqualTo, Email, Optional, Regexp

class RegistrationForm(FlaskForm):
    full_name = StringField('Nama Lengkap', validators=[DataRequired('Nama Lengkap wajib diisi.'), Length(min=2, max=100, message='Nama Lengkap harus antara 2 hingga 100 karakter.')])
    nomor_telepon = StringField('Nomor Telepon', validators=[DataRequired('Nomor Telepon wajib diisi.'), Length(min=10, max=15, message='Nomor Telepon harus antara 10 hingga 15 digit.'), Regexp(r'^\d+$', message='Nomor Telepon hanya boleh berisi angka.')])
    email = EmailField('Email', validators=[Optional(), Email('Format email tidak valid.')], description='Opsional') 
    password = PasswordField('Kata Sandi', validators=[DataRequired('Kata Sandi wajib diisi.'), Length(min=6, message='Kata Sandi minimal 6 karakter.')])
    confirm_password = PasswordField('Konfirmasi Kata Sandi', validators=[DataRequired('Konfirmasi Kata Sandi wajib diisi.'), EqualTo('password', message='Kata Sandi dan Konfirmasi tidak cocok.')])
    submit = SubmitField('Daftar Sekarang') 

class LoginForm(FlaskForm):
    nomor_telepon = StringField('Nomor Telepon', validators=[DataRequired('Nomor Telepon wajib diisi.')]) 
    password = PasswordField('Kata Sandi', validators=[DataRequired('Kata Sandi wajib diisi.')])
    submit = SubmitField('Masuk')
