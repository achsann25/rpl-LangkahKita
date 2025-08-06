from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash 
import random 
import os
from werkzeug.utils import secure_filename
from functools import wraps

# Definisi Form Pendaftaran dan Login (sudah ada)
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


# Konfigurasi Flask
app = Flask(__name__, template_folder='template') 
app.secret_key = 'kunci_rahasia_rpl_anda_yang_sangat_unik_dan_kuat_ini_harus_panjang_dan_acak_12345' 

DATABASE = 'database.db' 
# --- KONFIGURASI UPLOAD FILE ---
UPLOAD_FOLDER = 'static/images' # 
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'} # 

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER # 
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 
# --- DATA STATIS UNTUK LOGIN ADMIN ---
ADMIN_USERS = {
    '10123367': generate_password_hash('77621214', method='pbkdf2:sha256'),
    '10123366': generate_password_hash('77621214', method='pbkdf2:sha256'),
    '10123378': generate_password_hash('77621214', method='pbkdf2:sha256'),
    '10123353': generate_password_hash('77621214', method='pbkdf2:sha256')
}

# --- DEKORATOR PROTEKSI ADMIN ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            flash('Anda perlu masuk sebagai admin untuk mengakses halaman ini.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# Fungsi pembantu untuk memeriksa ekstensi file yang diizinkan
def allowed_file(filename): # Pastikan definisi fungsi ini ada
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
# Fungsi untuk mendapatkan koneksi ke database
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row 
    return conn

# Fungsi untuk inisialisasi (membuat) tabel database jika belum ada
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Tabel Products
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            deskripsi TEXT,
            harga REAL NOT NULL,
            stok INTEGER NOT NULL,
            gambar_url TEXT,
            merek TEXT,
            kategori TEXT, 
            ukuran_tersedia TEXT
        )
    ''')
    
    # Tabel users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL, 
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE,
            nomor_telepon TEXT UNIQUE NOT NULL, 
            nama_lengkap TEXT,
            alamat TEXT
        )
    ''')
    
    conn.commit() 
    conn.close() 

with app.app_context():
    init_db()

# --- DUMMY DATA PRODUK (DIHAPUS, SEKARANG AMBIL DARI DATABASE) ---
# dummy_products = [...]

# --- ROUTES UNTUK ANTARMUKA USER (AKAN AMBIL DARI DB) ---

@app.route('/')
def index():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products ORDER BY id DESC LIMIT 9').fetchall() 
    conn.close()
    return render_template('index.html', products=products) 

# app.py

@app.route('/products')
def products():
    category_filter = request.args.get('kategori')
    brand_filter = request.args.get('merek')
    min_price = request.args.get('min_price', type=float) 
    max_price = request.args.get('max_price', type=float) 

    conn = get_db_connection()
    query = 'SELECT * FROM products WHERE 1=1' 
    params = []

    if category_filter:
        if category_filter == 'pria':
            query += ' AND (kategori = ? OR kategori = ?)'
            params.extend(['pria', 'unisex'])
        elif category_filter == 'wanita':
            query += ' AND (kategori = ? OR kategori = ?)'
            params.extend(['wanita', 'unisex'])
        else:  
            query += ' AND kategori = ?'
            params.append(category_filter)

    if brand_filter:
        query += ' AND merek = ?'
        params.append(brand_filter)

    if min_price is not None:
        query += ' AND harga >= ?'
        params.append(min_price)

    if max_price is not None:
        query += ' AND harga <= ?'
        params.append(max_price)

    all_products = conn.execute(query, params).fetchall()
    conn.close()

    products_to_display = all_products[:9] 

    return render_template('products.html', 
                           products=products_to_display, 
                           active_category=category_filter, 
                           active_brand=brand_filter,
                           min_price=min_price,
                           max_price=max_price)
@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if product is None:
        flash('Produk tidak ditemukan!', 'error')
        return redirect(url_for('products'))
    
    product_dict = dict(product) 
    if product_dict.get('ukuran_tersedia'):
        product_dict['ukuran_tersedia_list'] = [s.strip() for s in product_dict['ukuran_tersedia'].split(',')]
    else:
        product_dict['ukuran_tersedia_list'] = []
            
    return render_template('product_detail.html', product=product_dict) 

# app.py

@app.route('/brands')
def brands():
    conn = get_db_connection()

    # --- UBAH BAGIAN INI ---
    # Daftar merek yang ingin Anda tampilkan secara spesifik
    specific_brands = ['Adidas', 'Nike', 'Puma', 'Converse']

    # Ambil produk hanya untuk merek-merek spesifik ini
    # Gunakan placeholder (?) dan params untuk keamanan SQL Injection
    query_brands = "SELECT DISTINCT merek FROM products WHERE merek IN ({}) AND merek IS NOT NULL AND merek != ''".format(','.join('?' * len(specific_brands)))
    unique_brands_raw = conn.execute(query_brands, specific_brands).fetchall()

    unique_brands = [brand[0] for brand in unique_brands_raw]
    # --- AKHIR PERUBAHAN ---

    products = conn.execute('SELECT * FROM products ORDER BY id DESC LIMIT 8').fetchall() 
    conn.close()
    return render_template('brands.html', brands=unique_brands, products=products)
@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    item_for_checkout = None
    
    if request.method == 'POST':
        product_id = request.form.get('product_id', type=int)
        quantity = request.form.get('quantity', type=int) or 1 
        selected_size = request.form.get('selected_size') 
        
        conn = get_db_connection()
        product_data = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
        conn.close()

        if product_data:
            item_for_checkout = {
                'id': product_data['id'],
                'nama': product_data['nama'],
                'harga': product_data['harga'],
                'gambar_url': product_data['gambar_url'],
                'quantity': quantity,
                'subtotal': product_data['harga'] * quantity,
                'selected_size': selected_size 
            }
            session['item_for_checkout'] = item_for_checkout 

            return render_template('checkout.html', item_for_checkout=item_for_checkout)

        else:
            flash('Produk tidak ditemukan untuk proses checkout.', 'error')
            return redirect(url_for('index'))

    item_for_checkout = session.get('item_for_checkout') 
    return render_template('checkout.html', item_for_checkout=item_for_checkout)


@app.route('/payment_page', methods=['POST']) 
def payment_page():
    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', type=int)
    selected_size = request.form.get('selected_size') 

    item_for_payment = None
    if product_id:
        conn = get_db_connection()
        product_data = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
        conn.close()

        if product_data:
            item_for_payment = {
                'id': product_data['id'],
                'nama': product_data['nama'],
                'harga': product_data['harga'],
                'gambar_url': product_data['gambar_url'],
                'quantity': quantity,
                'subtotal': product_data['harga'] * quantity,
                'selected_size': selected_size 
            }
    
    shipping_info = {
        'nama_lengkap': request.form.get('nama_lengkap'),
        'alamat': request.form.get('alamat'),
        'provinsi': request.form.get('provinsi'),
        'kota': request.form.get('kota'),
        'kecamatan': request.form.get('kecamatan'),
        'kodepos': request.form.get('kodepos'),
        'nomor_telepon': request.form.get('nomor_telepon'),
        'email': request.form.get('email', 'N/A'), 
        'shipping_method': request.form.get('shipping_method', 'Standard (Rp 15.000)') 
    }

    return render_template('payment.html', 
                           item_for_payment=item_for_payment, 
                           shipping_info=shipping_info)

# app.py (di dalam route /order_confirmation)

# app.py (di dalam route /order_confirmation)

# app.py

# ... (kode lainnya di atas) ...

@app.route('/order_confirmation', methods=['POST'])
def order_confirmation():
    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', type=int)
    selected_size = request.form.get('selected_size') 

    item_name = request.form.get('item_name')
    total_price = request.form.get('total_price', type=float) 
    customer_name = request.form.get('customer_name')
    customer_phone = request.form.get('nomor_telepon') # Pastikan ini sesuai dengan 'name' di form payment.html
    customer_address = request.form.get('alamat') # Pastikan ini sesuai dengan 'name' di form payment.html
    selected_shipping_method = request.form.get('shipping_method') # Pastikan ini sesuai dengan 'name' di form payment.html

    # --- Bagian PENTING yang harus ada dan benar ---
    selected_payment_method = request.form.get('payment_method') # <--- Pastikan ini mengambil nilai dari form

    payment_details = {}
    if selected_payment_method == 'Virtual Account':
        payment_details['va_number'] = ''.join(random.choices('0123456789', k=16)) # Simulasi VA
        payment_details['bank_name'] = 'BCA'
        payment_details['instructions'] = 'Lakukan transfer ke nomor Virtual Account di atas.'
    elif selected_payment_method == 'QRIS Pay':
        payment_details['qr_code_url'] = url_for('static', filename='images/qris_placeholder.png') # Gambar QRIS placeholder
        payment_details['instructions'] = 'Scan QR Code di atas untuk menyelesaikan pembayaran.'
    elif selected_payment_method == 'Credit Card':
        payment_details['instructions'] = 'Pembayaran kartu kredit akan diproses melalui gateway pembayaran. Anda akan menerima notifikasi status.'
    else: # Default jika tidak ada atau metode lain
        payment_details['instructions'] = 'Pembayaran dilakukan sesuai metode yang dipilih.'
    # --- Akhir Bagian PENTING ---

    order_id = ''.join(random.choices('0123456789ABCDEF', k=8)) 

    session.pop('item_for_checkout', None) 

    order_successful = True 

    if order_successful:
        flash(f'Pemesanan Berhasil! Nomor Pesanan Anda: {order_id}', 'success')
        return render_template('order_confirmation.html',
                               order_id=order_id,
                               item_name=item_name,
                               total_price=total_price,
                               customer_name=customer_name,
                               customer_phone=customer_phone,
                               customer_address=customer_address,
                               payment_method=selected_payment_method, # <--- Pastikan ini dikirim
                               shipping_method=selected_shipping_method,
                               selected_size=selected_size,
                               payment_details=payment_details) # <--- Pastikan ini dikirim
    else:
        flash('Pemesanan Gagal. Terjadi kesalahan saat memproses pesanan Anda.', 'error')
        return redirect(url_for('index'))
    
# --- ROUTE UNTUK LOGIN ADMIN DAN PROTEKSINYA ---

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Cek kredensial dari data statis (hardcoded)
        if username in ADMIN_USERS and check_password_hash(ADMIN_USERS[username], password):
            session['admin_logged_in'] = True
            flash('Login Admin Berhasil!', 'success')
            return redirect(url_for('admin_products'))
        else:
            flash('Login Gagal: Username atau password salah.', 'error')

    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Anda telah berhasil keluar dari Admin Panel.', 'info')
    return redirect(url_for('index'))

# --- ROUTE UNTUK MANAJEMEN PRODUK OLEH ADMIN ---
@app.route('/admin/products')
def admin_products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return render_template('admin_products.html', products=products)

@app.route('/admin/products/add', methods=['GET', 'POST'])
def admin_add_product():
    conn = get_db_connection() # Pindahkan koneksi ke sini agar bisa digunakan di GET dan POST

    if request.method == 'POST':
        # ... (kode POST Anda yang sudah ada) ...
        nama = request.form['nama']
        deskripsi = request.form['deskripsi']
        harga = float(request.form['harga'])
        stok = int(request.form['stok'])

        gambar_url = '' 
        if 'gambar' in request.files:
            file = request.files['gambar']
            if file.filename == '':
                flash('Tidak ada file gambar yang dipilih.', 'warning')
            elif file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                gambar_url = filename 
            else:
                flash('Jenis file gambar tidak diizinkan.', 'error')
                # Ambil merek unik lagi untuk render ulang form
                unique_brands_raw = conn.execute('SELECT DISTINCT merek FROM products WHERE merek IS NOT NULL AND merek != ""').fetchall()
                unique_brands = [brand[0] for brand in unique_brands_raw]
                conn.close() # Tutup koneksi sebelum return
                return render_template('admin_add_product.html', brands=unique_brands) 

        # Merek sekarang diambil dari form, tapi nilainya dari dropdown
        merek = request.form['merek'] 
        kategori = request.form.get('kategori', '') 
        ukuran_tersedia = request.form.get('ukuran_tersedia', '')

        conn.execute('INSERT INTO products (nama, deskripsi, harga, stok, gambar_url, merek, kategori, ukuran_tersedia) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                     (nama, deskripsi, harga, stok, gambar_url, merek, kategori, ukuran_tersedia))
        conn.commit()
        conn.close() # Tutup koneksi setelah commit
        flash('Produk berhasil ditambahkan!', 'success')
        return redirect(url_for('admin_products'))

    # Logika untuk metode GET (saat pertama kali membuka form)
    unique_brands_raw = conn.execute('SELECT DISTINCT merek FROM products WHERE merek IS NOT NULL AND merek != ""').fetchall()
    unique_brands = [brand[0] for brand in unique_brands_raw]
    conn.close() # Tutup koneksi setelah mengambil data
    return render_template('admin_add_product.html', brands=unique_brands)
@app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
def admin_edit_product(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()

    if product is None:
        flash('Produk tidak ditemukan!', 'error')
        conn.close()
        return redirect(url_for('admin_products'))

    if request.method == 'POST':
        nama = request.form['nama']
        deskripsi = request.form['deskripsi']
        harga = float(request.form['harga'])
        stok = int(request.form['stok'])
        
        # --- START REVISI: Penanganan Upload Gambar ---
        gambar_url = product['gambar_url'] # Pertahankan gambar lama sebagai default
        if 'gambar' in request.files:
            file = request.files['gambar']
            if file.filename == '':
                # Tidak ada file baru dipilih, gunakan gambar_url lama
                pass 
            elif file and allowed_file(file.filename):
                # Ada file baru yang valid, simpan dan update gambar_url
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                gambar_url = filename 
            else:
                # File tidak valid (ekstensi tidak diizinkan)
                flash('Jenis file gambar tidak diizinkan.', 'error')
                # Ambil merek unik lagi untuk render ulang form jika ada error
                unique_brands_raw = conn.execute('SELECT DISTINCT merek FROM products WHERE merek IS NOT NULL AND merek != ""').fetchall()
                unique_brands = [brand[0] for brand in unique_brands_raw]
                conn.close() # Tutup koneksi sebelum return
                # Kirim data produk yang tidak berubah ke template agar form tetap terisi
                return render_template('admin_edit_product.html', product=product, brands=unique_brands) 
        # --- END REVISI: Penanganan Upload Gambar ---

        # --- START REVISI: Penanganan Dropdown Merek ('Lainnya') ---
        selected_merek = request.form['merek'] # Ambil nilai dari dropdown
        if selected_merek == 'Lainnya':
            merek = request.form['merek_lainnya'] # Ambil dari input teks 'merek_lainnya'
            if not merek: # Validasi jika 'Lainnya' dipilih tapi input kosong
                 flash('Nama merek baru wajib diisi jika memilih "Lainnya".', 'error')
                 unique_brands_raw = conn.execute('SELECT DISTINCT merek FROM products WHERE merek IS NOT NULL AND merek != ""').fetchall()
                 unique_brands = [brand[0] for brand in unique_brands_raw]
                 conn.close()
                 return render_template('admin_edit_product.html', product=product, brands=unique_brands) 
        else:
            merek = selected_merek # Gunakan nilai dari dropdown
        # --- END REVISI: Penanganan Dropdown Merek ---

        kategori = request.form.get('kategori', '') # Kategori sudah dari dropdown sekarang
        ukuran_tersedia = request.form.get('ukuran_tersedia', '')

        # Eksekusi UPDATE ke database dengan gambar_url dan merek yang sudah diupdate
        conn.execute('UPDATE products SET nama = ?, deskripsi = ?, harga = ?, stok = ?, gambar_url = ?, merek = ?, kategori = ?, ukuran_tersedia = ? WHERE id = ?',
                     (nama, deskripsi, harga, stok, gambar_url, merek, kategori, ukuran_tersedia, product_id))
        conn.commit()
        conn.close()
        flash('Produk berhasil diperbarui!', 'success')
        return redirect(url_for('admin_products'))
    
    # Logika untuk metode GET (saat pertama kali membuka form edit)
    unique_brands_raw = conn.execute('SELECT DISTINCT merek FROM products WHERE merek IS NOT NULL AND merek != ""').fetchall()
    unique_brands = [brand[0] for brand in unique_brands_raw]
    conn.close()
    return render_template('admin_edit_product.html', product=product, brands=unique_brands) # Pastikan 'brands' dikirim ke template

@app.route('/admin/products/delete/<int:product_id>', methods=['POST'])
def admin_delete_product(product_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()
    flash('Produk berhasil dihapus!', 'info')
    return redirect(url_for('admin_products'))

# --- ROUTE UNTUK PENDAFTARAN, LOGIN, LOGOUT, DAN AKUN PENGGUNA ---

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        full_name = form.full_name.data
        nomor_telepon = form.nomor_telepon.data
        email = form.email.data
        password = form.password.data
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (nama_lengkap, nomor_telepon, email, password_hash, username) VALUES (?, ?, ?, ?, ?)',
                         (full_name, nomor_telepon, email, hashed_password, nomor_telepon)) # Menggunakan nomor_telepon sebagai username
            conn.commit()
            flash('Pendaftaran Berhasil! Silakan masuk.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            conn.rollback()
            # Cek apakah error karena nomor telepon atau email sudah terdaftar
            existing_user_phone = conn.execute('SELECT id FROM users WHERE nomor_telepon = ?', (nomor_telepon,)).fetchone()
            existing_user_email = None
            if email: # Hanya cek email jika diisi
                existing_user_email = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()

            if existing_user_phone:
                flash('Pendaftaran Gagal: Nomor telepon sudah terdaftar.', 'error')
            elif existing_user_email:
                flash('Pendaftaran Gagal: Email sudah terdaftar.', 'error')
            else:
                flash('Pendaftaran Gagal: Terjadi kesalahan.', 'error')
        finally:
            conn.close()
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        nomor_telepon = form.nomor_telepon.data
        password = form.password.data

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE nomor_telepon = ?', (nomor_telepon,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['nama_lengkap']
            flash(f'Login Berhasil! Selamat datang, {user["nama_lengkap"]}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Login Gagal: Nomor Telepon atau kata sandi salah.', 'error')
    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    flash('Anda telah berhasil keluar.', 'info')
    return redirect(url_for('index'))

@app.route('/account_page')
def account_page():
    if 'user_id' not in session:
        flash('Anda perlu masuk untuk mengakses halaman akun.', 'warning')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()

    if user is None: # Kasus jika user_id di session tidak ditemukan di DB
        session.pop('user_id', None)
        session.pop('user_name', None)
        flash('Sesi Anda tidak valid. Silakan masuk kembali.', 'error')
        return redirect(url_for('login'))

    return render_template('account_page.html', user=user)
    
if __name__ == '__main__':
    app.run(debug=True)
