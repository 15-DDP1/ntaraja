from flask import request

ENGLISH = {'(Tidak dijawab)': '(Unanswered)',
 '. Lengkapi data ini satu kali untuk mulai mengakses arsip dan kuis.': '. Complete your profile to access '
                                                                        'the archive and quizzes.',
 '5 palet warna': '5 color palettes',
 'Ada kuis aktif. Pilih lanjutkan atau mulai kuis baru.': 'You have an active quiz. Resume it or start a new '
                                                          'one.',
 'Akun SSO:': 'SSO account:',
 'Angkatan': 'Entry year',
 'Arsip': 'Archive',
 'Arsip Kuliah': 'Course archive',
 'Batas waktu tetap divalidasi oleh server saat jawaban dikumpulkan.': 'The server checks the deadline when '
                                                                       'you submit your answers.',
 'Batas waktu:': 'Deadline:',
 'Belum Ada Kunci Jawaban': 'No answer key',
 'Belum ada soal yang sesuai dengan filter.': 'No questions match these filters.',
 'Benar': 'Correct',
 'Berikutnya': 'Next',
 'Buka Menu': 'Open menu',
 'Data berhasil diunggah.': 'Upload complete.',
 'Draf belum dapat dimuat.': 'Could not load your draft.',
 'Draf berubah di perangkat lain. Buka versi terbaru.': 'Your draft changed on another device. Open the '
                                                        'latest version.',
 'Draf kuis belum dapat dimuat.': 'Could not load your quiz draft.',
 'Draf kuis tersimpan.': 'Quiz draft saved.',
 'Draf sudah berubah. Buka versi terbaru.': 'Your draft has changed. Open the latest version.',
 'Draf sudah berubah. Pilih kembali kuis yang ingin dimulai.': 'The draft has changed. Choose the quiz you '
                                                               'want to start again.',
 'Durasi harus berupa angka 1 sampai 180 menit.': 'Enter a duration between 1 and 180 minutes.',
 'Evaluasi Mandiri': 'Self-assessment',
 'Evaluasi mandiri': 'Self-assessment',
 'Format file tidak didukung.': 'Unsupported file format.',
 'Ganti Bahasa': 'Switch language',
 'Hasil Quiz': 'Quiz results',
 'Ilmu Komputer (Reguler)': 'Computer Science (Regular)',
 'Isi pertanyaan pada setiap soal yang dicentang.': 'Enter a question in each active slot.',
 'Jawaban Anda:': 'Your answer:',
 'Jawaban Essay': 'Essay answer',
 'Jawaban belum dapat dinilai.': 'Could not grade your answers.',
 'Jenis soal tidak dikenal.': 'Unknown question type.',
 'Judul, mata kuliah, dan kategori harus diisi.': 'Enter a title, course and category.',
 'Jumlah soal': 'Number of questions',
 'Jumlah soal harus berupa bilangan bulat positif.': 'Enter a positive whole number of questions.',
 'KKI (Kelas Khusus Internasional)': 'KKI (International Class)',
 'Katalog belum dapat dimuat. Periksa koneksi Supabase.': 'Could not load the catalog. Check the Supabase '
                                                          'connection.',
 'Kategori': 'Category',
 'Kembali ke Beranda': 'Return home',
 'Kuis belum dapat dimulai. Periksa tabel questions di Supabase.': 'Could not start the quiz. Check the '
                                                                   'questions table in Supabase.',
 'Kuis ini sudah ditutup.': 'This quiz has already ended.',
 'Kuis sudah berubah. Periksa versi terbaru.': 'The quiz has changed. Check the latest version.',
 'Kumpulkan Jawaban': 'Submit answers',
 'Kunci Jawaban:': 'Answer key:',
 'Kunci jawaban': 'Answer key',
 'Lengkapi Profil': 'Complete profile',
 'Lengkapi Profil Anda': 'Complete your profile',
 'Lihat hasil': 'View result',
 'Lihat semua riwayat': 'View all',
 'Mahasiswa': 'Student',
 'Mainkan Quiz Lagi': 'Take another quiz',
 'Maksimal 50 soal per unggahan. Pilih + Tambah soal untuk membuka pertanyaan berikutnya.': 'Upload up to 50 '
                                                                                            'questions at '
                                                                                            'once. Select + '
                                                                                            'Add question to '
                                                                                            'open the next '
                                                                                            'one.',
 'Masuk': 'Sign in',
 'Masukkan angkatan dalam format tahun, misalnya 2025.': 'Enter your entry year, for example 2025.',
 'Mata kuliah tidak sesuai dengan semester yang dipilih.': 'The course does not belong to the selected '
                                                           'semester.',
 'Materi': 'Course material',
 'Melewati Batas Waktu': 'Submitted late',
 'Minimal satu pertanyaan harus diisi.': 'Enter at least one question.',
 'Mulai login dari aplikasi ini.': 'Start sign-in from the app.',
 'Nama Lengkap': 'Full name',
 'Nama panggilan maksimal 40 karakter.': 'Nicknames can contain up to 40 characters.',
 'Nama panggilan untuk arsip (opsional)': 'Archive nickname (optional)',
 'Onboarding Mahasiswa': 'Student registration',
 'PG': 'Multiple choice',
 'PG benar': 'multiple-choice answers correct',
 'PG,': 'multiple choice,',
 'Pembahasan:': 'Explanation:',
 'Pengaturan tampilan berhasil diperbarui.': 'Appearance settings updated.',
 'Pengumpulan gagal. Periksa draf lalu coba kembali.': 'Submission failed. Check your draft and try again.',
 'Periksa panjang nama lengkap dan nama panggilan.': 'Enter a full name of up to 120 characters and a '
                                                     'nickname of up to 40.',
 'Pilih file arsip yang akan diunggah.': 'Select an archive file to upload.',
 'Pilih jurusan': 'Select a major',
 'Pilih jurusan yang tersedia.': 'Select a major from the list.',
 'Pilih kunci A–E yang opsi jawabannya telah diisi.': 'Choose a key from A–E with a matching answer option.',
 'Profil belum dapat diperiksa. Pastikan koneksi Supabase tersedia.': 'Could not check your profile. Check '
                                                                      'the Supabase connection.',
 'Profil belum tersimpan. Periksa konfigurasi Supabase.': 'Profile could not be saved. Check the Supabase '
                                                          'configuration.',
 'Profil berhasil disimpan.': 'Profile saved.',
 'Program / Jurusan': 'Program / major',
 'Ringkasan': 'Overview',
 'Riwayat arsip': 'Archive history',
 'Riwayat kuis': 'Quiz history',
 'Salah': 'Incorrect',
 'Sebagian soal tidak dapat dimuat. Draf masih tersimpan.': 'Some questions could not be loaded. Your draft '
                                                            'is still saved.',
 'Sebelumnya': 'Previous',
 'Selesai': 'Completed',
 'Semua Kategori': 'All categories',
 'Semua Mata Kuliah': 'All courses',
 'Semua Matkul': 'All courses',
 'Semua soal': 'All questions',
 'Simpan & kembali ke beranda': 'Save and return home',
 'Simpan Profil & Lanjut': 'Save profile and continue',
 'Sistem Informasi (Reguler)': 'Information Systems (Regular)',
 'Soal': 'Question',
 'Soal tidak dapat dimuat.': 'Could not load the questions.',
 'Statistik kuis belum dapat dimuat.': 'Could not load quiz statistics.',
 'Tahun': 'Year',
 'Tepat Waktu': 'On time',
 'Tiket SSO tidak ditemukan. Silakan masuk kembali.': 'SSO ticket missing. Sign in again.',
 'Timer Aktif': 'Timer running',
 'Tulis jawaban Anda di sini...': 'Write your answer here...',
 'Tutup Menu': 'Close menu',
 'UAS': 'Final exam',
 'UTS': 'Midterm',
 'Upload Materi & Soal': 'Upload materials and questions',
 'Upload gagal. Periksa koneksi Storage dan tabel Supabase.': 'Upload failed. Check storage and the Supabase '
                                                              'tables.',
 'Urutan': 'Sort order',
 'soal dievaluasi mandiri': 'questions for self-assessment',
 'soal dikerjakan': 'questions in this attempt',
 'soal. Jawab seluruh pertanyaan lalu tekan Kumpulkan Jawaban.': 'questions. Answer the questions, then '
                                                                 'select Submit answers.'}


ENGLISH.update({'respons bukan XML CAS.': 'response was not CAS XML.', 'validasi ditolak.': 'validation denied.', 'Identitas pengguna kosong.': 'No user identity was returned.', 'Percobaan login sudah berubah. Mulai kembali.': 'The sign-in attempt has changed. Start again.', 'Validasi pertama belum selesai. Mulai login kembali.': 'Validation is still pending. Start sign-in again.'})


def tr(text):
    if request.cookies.get("ui_lang") == "en":
        return ENGLISH.get(text, text)
    return text
