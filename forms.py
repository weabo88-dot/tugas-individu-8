from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    SelectField,
    IntegerField,
    TextAreaField,
    SubmitField,
    PasswordField
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    NumberRange,
    Regexp,
    Optional,
    ValidationError
)

KODE_TERPAKAI = set()


class LoginForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username wajib diisi."),
            Length(max=30)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password wajib diisi.")
        ]
    )

    submit = SubmitField("Masuk")


def bersihkan(nilai):
    """Hapus spasi di awal/akhir teks sebelum divalidasi."""
    return nilai.strip() if isinstance(nilai, str) else nilai


class AngkaField(IntegerField):
    """IntegerField dengan pesan error berbahasa Indonesia."""

    def process_formdata(self, valuelist):
        if not valuelist or not valuelist[0].strip():
            self.data = None
            return

        try:
            self.data = int(valuelist[0])
        except ValueError:
            self.data = None
            raise ValueError("Harus berupa angka bulat")


class KontakForm(FlaskForm):
    """Form 1 (publik): kirim pesan ke pemilik website."""

    nama = StringField(
        "Nama Lengkap",
        filters=[bersihkan],
        validators=[
            DataRequired(message="Nama wajib diisi"),
            Length(min=3, max=50, message="Nama harus 3-50 karakter")
        ]
    )

    email = StringField(
        "Email",
        filters=[bersihkan],
        validators=[
            DataRequired(message="Email wajib diisi"),
            Email(message="Format email tidak valid")
        ]
    )

    telepon = StringField(
        "No. HP (opsional)",
        filters=[bersihkan],
        validators=[
            Optional(),
            Regexp(
                r"^08\d{8,11}$",
                message="Gunakan format 08xxxxxxxxxx (10-13 digit)"
            )
        ]
    )

    subjek = SelectField(
        "Subjek",
        choices=[
            ("", "-- Pilih subjek --"),
            ("Pertanyaan", "Pertanyaan"),
            ("Kolaborasi", "Ajakan Kolaborasi"),
            ("Saran", "Kritik & Saran")
        ],
        validators=[
            DataRequired(message="Pilih salah satu subjek")
        ]
    )

    pesan = TextAreaField(
        "Pesan",
        filters=[bersihkan],
        validators=[
            DataRequired(message="Pesan wajib diisi"),
            Length(min=10, max=500, message="Pesan harus 10-500 karakter")
        ]
    )

    submit = SubmitField("Kirim Pesan")


class MatkulForm(FlaskForm):
    """Form 2 (admin): tambah mata kuliah."""

    kode = StringField(
        "Kode Mata Kuliah",
        filters=[bersihkan],
        validators=[
            DataRequired(message="Kode wajib diisi"),
            Regexp(r"^\d{8}$", message="Kode harus 8 digit angka")
        ]
    )

    matkul = StringField(
        "Nama Mata Kuliah",
        filters=[bersihkan],
        validators=[
            DataRequired(message="Nama mata kuliah wajib diisi"),
            Length(min=3, max=60, message="Nama harus 3-60 karakter")
        ]
    )

    semester = AngkaField(
        "Semester",
        validators=[
            DataRequired(message="Semester wajib diisi"),
            NumberRange(min=1, max=14, message="Semester antara 1-14")
        ]
    )

    sks = AngkaField(
        "SKS",
        validators=[
            DataRequired(message="SKS wajib diisi"),
            NumberRange(min=1, max=6, message="SKS antara 1-6")
        ]
    )

    nilai = SelectField(
        "Nilai",
        choices=[
            ("", "-- Pilih nilai --"),
            ("A", "A"),
            ("AB", "AB"),
            ("B", "B"),
            ("BC", "BC"),
            ("C", "C"),
            ("D", "D"),
            ("E", "E")
        ],
        validators=[
            DataRequired(message="Pilih nilai")
        ]
    )

    submit = SubmitField("Simpan Mata Kuliah")

    # Validator kustom: kode tidak boleh kembar
    def validate_kode(self, field):
        if field.data in KODE_TERPAKAI:
            raise ValidationError("Kode sudah terdaftar")
