import os
from datetime import datetime
from flask import (Flask, render_template, request, redirect,
                   url_for, flash, session)
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_jwt_extended import (JWTManager, create_access_token,
                                get_jwt, get_jwt_identity, jwt_required)
from werkzeug.security import check_password_hash

from config import Config
from users import USERS
from auth import login_required, role_required
from forms import KontakForm, MatkulForm, LoginForm, KODE_TERPAKAI

app = Flask(__name__)
# Semua konfigurasi rahasia dibaca dari environment variable (lihat config.py)
app.config.from_object(Config)
if not app.config["SECRET_KEY"] or not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY / JWT_SECRET_KEY belum diisi (cek .env atau Environment di hosting)")

csrf = CSRFProtect(app)  # CSRF aktif untuk semua request POST
jwt = JWTManager(app)

BOBOT = {"A": 4.0, "AB": 3.5, "B": 3.0, "BC": 2.5, "C": 2.0, "D": 1.0, "E": 0.0}
BADGE = {"A": "success", "AB": "info", "B": "warning", "BC": "secondary"}

BIODATA = {
    "nama": "Eliazar Yasta Prarindra",
    "nbi": "1482500005",
    "prodi": "Sistem dan Teknologi Informasi",
}

DAFTAR_NILAI = [
    {"kode": "14823192", "matkul": "Arsitektur dan Organisasi Komputer", "semester": 2, "sks": 2, "nilai": "AB"},
    {"kode": "14823372", "matkul": "Statistika dan Probabilitas", "semester": 2, "sks": 2, "nilai": "A"},
    {"kode": "14823274", "matkul": "Pemrograman Berorientasi Objek", "semester": 2, "sks": 4, "nilai": "A"},
    {"kode": "14823313", "matkul": "Sistem Basis Data", "semester": 2, "sks": 3, "nilai": "AB"},
    {"kode": "14823393", "matkul": "Interaksi Manusia Komputer", "semester": 2, "sks": 3, "nilai": "B"},
    {"kode": "14823333", "matkul": "Algoritma dan Struktur Data", "semester": 2, "sks": 3, "nilai": "A"},
    {"kode": "14823153", "matkul": "Teknologi Informasi dan Aplikasi Bisnis Berkembang", "semester": 2, "sks": 3, "nilai": "B"},
]

PESAN_MASUK = []  # penampung pesan dari form kontak
KODE_TERPAKAI.update(m["kode"] for m in DAFTAR_NILAI)


def olah_nilai():
    """Tambahkan N.K (sks x bobot) dan warna badge ke tiap mata kuliah."""
    return [
        {**m, "nk": m["sks"] * BOBOT[m["nilai"]], "badge": BADGE.get(m["nilai"], "secondary")}
        for m in DAFTAR_NILAI
    ]


def rekap():
    data = olah_nilai()
    total_sks = sum(m["sks"] for m in data)
    total_nk = sum(m["nk"] for m in data)
    ipk = round(total_nk / total_sks + 1e-9, 2)
    return total_sks, total_nk, ipk


# ---------- Halaman publik ----------
@app.route("/")
def index():
    return render_template("index.html", bio=BIODATA)


@app.route("/nilai")
def nilai():
    total_sks, total_nk, ipk = rekap()
    return render_template(
        "nilai.html",
        daftar=olah_nilai(),
        total_sks=total_sks,
        total_nk=total_nk,
        ipk=ipk,
    )


# ---------- Autentikasi (session) ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("akun"))
    form = LoginForm()
    if form.validate_on_submit():
        nama = form.username.data.strip().lower()
        user = USERS.get(nama)
        if user and check_password_hash(user["password"], form.password.data):
            session.clear()
            session["username"] = nama
            session["role"] = user["role"]
            flash(f"Selamat datang, {user['nama']}!", "success")
            tujuan = request.args.get("next", "")
            if not (tujuan.startswith("/") and not tujuan.startswith("//")):
                tujuan = url_for("admin_dashboard") if user["role"] == "admin" else url_for("akun")
            return redirect(tujuan)
        # pesan sama untuk username salah maupun password salah
        flash("Username atau password salah.", "danger")
    return render_template("login.html", form=form)


@app.route("/logout")
def logout():
    session.clear()
    flash("Kamu sudah logout.", "info")
    return redirect(url_for("login"))


@app.route("/akun")
@login_required
def akun():
    username = session["username"]
    pesan_saya = [p for p in PESAN_MASUK if p.get("pengirim") == username]
    return render_template("akun.html", username=username,
                           user=USERS[username], pesan_saya=pesan_saya)


# ---------- Dashboard admin (hanya role admin) ----------
@app.route("/admin")
@login_required
@role_required("admin")
def admin_dashboard():
    data = olah_nilai()
    total_sks, total_nk, ipk = rekap()
    statistik = [
        {"label": "Mata Kuliah", "nilai": len(data), "warna": "primary", "ikon": "📚"},
        {"label": "Total SKS", "nilai": total_sks, "warna": "success", "ikon": "🧮"},
        {"label": "IPK Semester 2", "nilai": f"{ipk:.2f}", "warna": "warning", "ikon": "🎓"},
        {"label": "Nilai A", "nilai": sum(1 for m in data if m["nilai"] == "A"), "warna": "info", "ikon": "⭐"},
    ]
    return render_template(
        "admin/dashboard.html",
        statistik=statistik,
        terbaru=data[:5],
        admin_nama=BIODATA["nama"],
    )


@app.route("/admin/matkul")
@login_required
@role_required("admin")
def admin_matkul():
    return render_template("admin/matkul.html", daftar=olah_nilai(), admin_nama=BIODATA["nama"])


@app.route("/admin/matkul/tambah", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_matkul_tambah():
    form = MatkulForm()
    if form.validate_on_submit():
        DAFTAR_NILAI.append({
            "kode": form.kode.data,
            "matkul": form.matkul.data,
            "semester": form.semester.data,
            "sks": form.sks.data,
            "nilai": form.nilai.data,
        })
        KODE_TERPAKAI.add(form.kode.data)
        flash(f"Mata kuliah {form.matkul.data} berhasil ditambahkan.", "success")
        return redirect(url_for("admin_matkul"))  # PRG
    return render_template("admin/matkul_tambah.html",
                           form=form, admin_nama=BIODATA["nama"])


@app.route("/admin/pesan")
@login_required
@role_required("admin")
def admin_pesan():
    return render_template("admin/pesan.html",
                           pesan_masuk=PESAN_MASUK,
                           admin_nama=BIODATA["nama"])


# ---------- Form kontak (publik) ----------
@app.route("/kontak", methods=["GET", "POST"])
def kontak():
    form = KontakForm()
    if form.validate_on_submit():
        PESAN_MASUK.insert(0, {
            "nama": form.nama.data,
            "email": form.email.data,
            "telepon": form.telepon.data,
            "subjek": form.subjek.data,
            "pesan": form.pesan.data,
            "waktu": datetime.now().strftime("%d-%m-%Y %H:%M"),
            "pengirim": session.get("username"),  # None jika belum login
        })
        flash(f"Terima kasih, {form.nama.data}! Pesanmu sudah terkirim.", "success")
        return redirect(url_for("kontak"))  # PRG
    return render_template("kontak.html", form=form)


# ---------- API dengan JWT ----------
@app.post("/api/login")
@csrf.exempt  # API JSON tidak memakai token CSRF, diamankan oleh JWT
def api_login():
    data = request.get_json(silent=True) or {}
    nama = str(data.get("username", "")).strip().lower()
    user = USERS.get(nama)
    if not user or not check_password_hash(user["password"], str(data.get("password", ""))):
        return {"msg": "Login gagal"}, 401
    token = create_access_token(identity=nama, additional_claims={"role": user["role"]})
    return {"access_token": token, "token_type": "Bearer"}


@app.get("/api/profil")
@jwt_required()
def api_profil():
    return {"username": get_jwt_identity(), "role": get_jwt().get("role")}


@app.get("/api/nilai")
@jwt_required()
def api_nilai():
    total_sks, total_nk, ipk = rekap()
    return {
        "ipk": ipk,
        "total_sks": total_sks,
        "mata_kuliah": [
            {"kode": m["kode"], "matkul": m["matkul"], "sks": m["sks"], "nilai": m["nilai"]}
            for m in olah_nilai()
        ],
    }


@app.get("/api/pesan")
@jwt_required()
def api_pesan():
    if get_jwt().get("role") != "admin":
        return {"msg": "Akses ditolak: khusus admin"}, 403
    return {"jumlah": len(PESAN_MASUK), "pesan": PESAN_MASUK}


# ---------- Error handler ----------
@app.errorhandler(CSRFError)
def csrf_error(e):
    flash("Token CSRF tidak valid atau kedaluwarsa. Silakan coba lagi.", "danger")
    return redirect(request.referrer or url_for("index"))


@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html"), 403


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")