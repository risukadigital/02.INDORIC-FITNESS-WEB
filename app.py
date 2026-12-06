
import os
import sqlite3
import secrets
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

# =====================================
# 1. PENGATURAN APLIKASI
# =====================================

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "indoric.db"

# Kunci admin untuk aktivasi anggota.
# Ganti nilainya sebelum website dipublikasikan.
ADMIN_KEY = os.environ.get(
    "INDORIC_ADMIN_KEY",
    "INDORIC-LOCAL-ADMIN-CHANGE-ME"
)

# Harga sementara, belum merupakan harga final bisnis.
REGISTRATION_FEE = 20

MEMBERSHIP_PRICES = {
    "annual": 300,
    "monthly": 35,
    "visit": 8
}


# =====================================
# 2. KONEKSI DATABASE
# =====================================

def koneksi_database():
    koneksi = sqlite3.connect(DATABASE)
    koneksi.row_factory = sqlite3.Row
    return koneksi


def siapkan_database():
    koneksi = koneksi_database()

    koneksi.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_code TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            address TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            email TEXT NOT NULL,
            membership_plan TEXT NOT NULL,
            registration_message TEXT,
            registration_fee REAL NOT NULL,
            membership_price REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING',
            registered_at TEXT NOT NULL,
            activated_at TEXT
        )
    """)

    koneksi.commit()
    koneksi.close()


# =====================================
# 3. FUNGSI PEMBANTU
# =====================================

def buat_kode_anggota():
    return "IND-" + secrets.token_hex(4).upper()


def respons_error(pesan, kode_status=400):
    return jsonify({"pesan": pesan}), kode_status


def admin_diizinkan():
    kunci = request.headers.get("X-Admin-Key", "")
    return secrets.compare_digest(kunci, ADMIN_KEY)


# =====================================
# 4. HALAMAN WEBSITE
# =====================================

@app.route("/")
def beranda():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/style.css")
def style():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
def script():
    return send_from_directory(BASE_DIR, "script.js")


@app.route("/assets/<path:nama_file>")
def assets(nama_file):
    return send_from_directory(BASE_DIR / "assets", nama_file)


# =====================================
# 5. API PENDAFTARAN ANGGOTA
# =====================================

@app.route("/api/membership-registration", methods=["POST"])
def pendaftaran_anggota():
    data = request.get_json(silent=True) or {}

    nama = str(data.get("nama", "")).strip()
    alamat = str(data.get("alamat", "")).strip()
    nomor_hp = str(data.get("nomorHP", "")).strip()
    email = str(data.get("email", "")).strip()
    paket = str(data.get("paket", "")).strip()
    pesan = str(data.get("pesan", "")).strip()

    if not all([nama, alamat, nomor_hp, email, paket]):
        return respons_error("Please complete all required fields.")

    if paket not in MEMBERSHIP_PRICES:
        return respons_error("Invalid membership plan.")

    kode_anggota = buat_kode_anggota()

    koneksi = koneksi_database()

    try:
        koneksi.execute("""
            INSERT INTO members (
                member_code,
                full_name,
                address,
                phone_number,
                email,
                membership_plan,
                registration_message,
                registration_fee,
                membership_price,
                status,
                registered_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
        """, (
            kode_anggota,
            nama,
            alamat,
            nomor_hp,
            email,
            paket,
            pesan,
            REGISTRATION_FEE,
            MEMBERSHIP_PRICES[paket],
            datetime.now().isoformat(timespec="seconds")
        ))

        koneksi.commit()

        return jsonify({
            "berhasil": True,
            "pesan": (
                "Registration received. Your membership status is PENDING. "
                "Please contact INDORIC FITNESS to complete payment."
            ),
            "kode": kode_anggota,
            "status": "PENDING"
        }), 201

    except sqlite3.Error:
        return respons_error(
            "Registration could not be saved. Please try again.",
            500
        )

    finally:
        koneksi.close()


# =====================================
# 6. API VERIFIKASI ANGGOTA
# =====================================

@app.route("/api/membership-verification", methods=["POST"])
def verifikasi_anggota():
    data = request.get_json(silent=True) or {}

    nama = str(data.get("nama", "")).strip()
    kode = str(data.get("kode", "")).strip().upper()

    if not nama or not kode:
        return respons_error("Please enter your member name and code.")

    koneksi = koneksi_database()

    try:
        anggota = koneksi.execute("""
            SELECT full_name, member_code, membership_plan, status
            FROM members
            WHERE LOWER(full_name) = LOWER(?)
            AND member_code = ?
        """, (nama, kode)).fetchone()

        if anggota is None:
            return respons_error(
                "Member information was not found.",
                404
            )

        status = anggota["status"]

        if status == "ACTIVE":
            pesan = "Membership verified. Your membership is ACTIVE."
        else:
            pesan = (
                "Your registration is recorded, but payment has not "
                "been confirmed. Your membership is still PENDING."
            )

        return jsonify({
            "berhasil": True,
            "pesan": pesan,
            "nama": anggota["full_name"],
            "kode": anggota["member_code"],
            "paket": anggota["membership_plan"],
            "status": status
        })

    finally:
        koneksi.close()


# =====================================
# 7. API ADMIN - MELIHAT PENDAFTAR
# =====================================

@app.route("/api/admin/members", methods=["GET"])
def daftar_anggota_admin():
    if not admin_diizinkan():
        return respons_error("Admin access denied.", 403)

    koneksi = koneksi_database()

    try:
        anggota = koneksi.execute("""
            SELECT
                id,
                member_code,
                full_name,
                phone_number,
                email,
                membership_plan,
                registration_fee,
                membership_price,
                status,
                registered_at
            FROM members
            ORDER BY id DESC
        """).fetchall()

        return jsonify([
            dict(baris) for baris in anggota
        ])

    finally:
        koneksi.close()


# =====================================
# 8. API ADMIN - AKTIVASI ANGGOTA
# =====================================

@app.route("/api/admin/activate", methods=["POST"])
def aktivasi_anggota():
    if not admin_diizinkan():
        return respons_error("Admin access denied.", 403)

    data = request.get_json(silent=True) or {}
    member_id = data.get("member_id")

    if not isinstance(member_id, int) or member_id <= 0:
        return respons_error("Invalid member ID.")

    koneksi = koneksi_database()

    try:
        anggota = koneksi.execute("""
            SELECT id, status
            FROM members
            WHERE id = ?
        """, (member_id,)).fetchone()

        if anggota is None:
            return respons_error("Member was not found.", 404)

        if anggota["status"] == "ACTIVE":
            return jsonify({
                "berhasil": True,
                "pesan": "This member is already ACTIVE."
            })

        koneksi.execute("""
            UPDATE members
            SET status = 'ACTIVE',
                activated_at = ?
            WHERE id = ?
        """, (
            datetime.now().isoformat(timespec="seconds"),
            member_id
        ))

        koneksi.commit()

        return jsonify({
            "berhasil": True,
            "pesan": "Membership successfully activated.",
            "status": "ACTIVE"
        })

    finally:
        koneksi.close()

# =====================================
# 9. MENJALANKAN SERVER
# =====================================

if __name__ == "__main__":
    siapkan_database()
    app.run(debug=True, port=5001)