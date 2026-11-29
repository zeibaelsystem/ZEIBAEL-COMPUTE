# ZEIBAEL COMPUTE

**Runner GitHub Actions publik untuk pekerjaan komputasi pengembangan ZEIBAEL · FREE-ONLY**

Repository ini berfungsi sebagai **mesin eksekusi sementara** ketika suatu pekerjaan benar-benar membutuhkan runtime di luar kemampuan operasi langsung GitHub Native Plugin. Fokusnya **bukan satu jenis output**, melainkan menjalankan pekerjaan pengembangan software yang sesuai: validasi, tes otomatis, menjalankan skrip terkontrol, memproses pekerjaan build, dan tugas CI lain yang dapat ditambahkan sesuai kebutuhan.

Repository utama dan data internal tetap berada di **ZEIBAEL-SYSTEM (private)**. Runner publik hanya menggunakan material yang memang aman diproses secara publik.

## Rolling parallel execution

Run independent software checks concurrently with the existing GitHub Actions runners. Public quality CI now has separate Python regression, Node browser/routing and manifest compilation jobs; the historical `Python runner regressions` check is an aggregate that requires all three to succeed. Existing modular CI retains max-parallel 20 and fail-fast false, subject to actual free runner availability; this is not a production worker pool.

GPT remains the only orchestrator. Group related changes in an atomic Git tree/commit on an isolated branch where the exact base tree is known; verify changed paths, retain parent history and update the branch with an expected-head check. No force push to main. Retry failed jobs only for transient failures on an unchanged commit; source or dependency changes require affected tests on the new commit. Never rerun a stale successful result as evidence for a changed commit. Public runner data remains public-safe only. No paid fallback or background ChatGPT execution.

## Structured Web Intelligence — fallback FREE-ONLY untuk Keenable SELECT

Keenable SELECT yang asli **tetap BLOCKED**: [landing page resmi](https://app.keenable.ai/select/start) menyatakan *Free Through October* (promosi sementara), sementara [dokumentasi MCP](https://docs.keenable.ai/select) menyatakan penggunaan ChatGPT OAuth dimeter terhadap organisasi. Tidak ada bukti berlangganan gratis permanen khusus SQL/SEM_* SELECT tanpa risiko biaya.

Untuk riset tabel besar, GPT memilih pencarian + pembacaan sumber publik dari provider yang memenuhi FREE-ONLY (misalnya Keenable **keyless** Search/Fetch), menyusun record terstruktur dengan URL sumber, lalu menjalankan **normalisasi/deduplikasi deterministik offline** (tanpa token, billing, API key, atau AI berbayar):

- [`scripts/structured_web_normalize.py`](scripts/structured_web_normalize.py) — normalisasi berdasarkan identitas fasilitas lengkap; lokasi kosong **tidak digabung otomatis**; unit kapasitas `cell`, `bess` dan lainnya **tidak dijumlahkan silang**; konflik sumber ditandai untuk audit; tanggal pengumuman terpisah dari tanggal update.
- [`tests/test_structured_web_normalize.py`](tests/test_structured_web_normalize.py) — tes regresi untuk deduplikasi, provenance, kapasitas, tanggal, dan data ambigu.
- Penggunaan lokal dengan Python standar: `python scripts/structured_web_normalize.py public_records.json result.json`. Input harus berupa list JSON, tiap record menggunakan `company`, `country`, `location`, `facility_type`, `chemistry_scope`, `project_id` (opsional), `event_date` (YYYY-MM-DD), `event_type` (`announcement`, `update`, atau lainnya), `status`, `capacity_gwh_per_year`, `capacity_basis`, dan `source_url`. Missing values harus `null`, bukan angka/URL rekaan.
- Input ini hanya aman untuk data publik. Jangan pernah memasukkan kode/identitas/data privat ke runner publik. Untuk dataset kecil, Grace dapat mengikuti aturan ini tanpa menjalankan script atau runner. Kode hanya memproses record yang sudah diekstrak — **tidak otomatis menelusuri web, membaca dokumen, menilai kebenaran sumber, atau menjalankan dirinya lintas-chat**.

Kebijakan orkestrasi utamanya tersedia di private [ZEIBAEL-SYSTEM `docs/EXECUTION_ROUTING_POLICY.md`](https://github.com/zeibaelsystem/ZEIBAEL-SYSTEM/blob/main/docs/EXECUTION_ROUTING_POLICY.md), §1D.

## Pemilihan jalur otomatis oleh Grace

**Benchmark Python dari perintah natural:** permintaan seperti "mengapa multithreading lebih lambat daripada multiprocessing? buktikan dengan benchmark" mempunyai manifest publik siap pakai `ci/jobs/python_parallelism_benchmark.json` (Linux, Windows, macOS), skrip `scripts/python_parallelism_benchmark.py`, dan pengujian hasil identik di `tests/test_python_parallelism_benchmark.py`. Untuk benchmark hardware/performa, **cek jalur ZEIBAEL-COMPUTE sebelum memilih pengukuran Python lokal**; jika GitHub MCP tidak mempunyai `workflow_dispatch`, pakai endpoint Hatchable admin-only `/api/github-dispatch` yang sudah ada dengan `workflow=ci`, `task=script`, `script_id=python_parallelism_benchmark`. Periksa hasil workflow, job logs, dan artefak JSON yang nyata. Jangan menyatakan jalur otomatis lintas-chat sudah terbukti hanya karena manifest ini ada.

Bos **tidak perlu** meminta “pakai GitHub Actions”, “jalankan di runner”, atau “panggil Hatchable”. Grace memilih sendiri:

1. **GitHub Native Plugin** untuk pekerjaan repository yang dapat dilakukan langsung.
2. **ZEIBAEL-COMPUTE** jika pekerjaan pengembangan memerlukan eksekusi pada runner GitHub-hosted.
3. **Hatchable ZEIBAEL SYSTEM** hanya sebagai dispatcher jika plugin native belum menyediakan pemicu `workflow_dispatch`.
4. **GitHub Native Plugin** kembali dipakai untuk membaca status/log dan menyimpan hasil yang sesuai ke repository privat selama pekerjaan berlangsung.

```text
Bos -> Grace -> Periksa kemampuan native
                    |
          +---------+----------+
          |                    |
    Bisa langsung         Perlu runner
          |                    |
    GitHub Plugin      GitHub Actions public
          |                    ^
          |          Hatchable hanya jika
          |          dispatch native tidak ada
          +----------+---------+
                     |
              Grace cek hasil
                     |
              Simpan ke private
              lewat GitHub Plugin
```

## Infrastruktur yang aktif

| Komponen | Peran |
|---|---|
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Workflow modular untuk pemeriksaan dan pekerjaan pengembangan |
| [`.github/workflows/artifact.yml`](.github/workflows/artifact.yml) | Workflow tambahan untuk menyiapkan keluaran proyek/skill publik |
| [`scripts/ci_driver.py`](scripts/ci_driver.py) | Pelaksana pekerjaan terdefinisi pada runner |
| [`tests/test_ci_driver.py`](tests/test_ci_driver.py) | Unit test dan pemeriksaan keselamatan skrip CI |
| [`scripts/job_plan.py`](scripts/job_plan.py) | Menyusun matrix dari job manifest yang telah direview |
| [`scripts/aggregate_results.py`](scripts/aggregate_results.py) | Membuat laporan JSON gabungan |
| [`ci/jobs/zeibael_selfcheck.json`](ci/jobs/zeibael_selfcheck.json) | Contoh pekerjaan paralel Python dan Node |
| [`ci/jobs/runtime_selfcheck.json`](ci/jobs/runtime_selfcheck.json) | Uji Go, Rust, Java, dan Docker |
| [`ci/jobs/compiler_build_selfcheck.json`](ci/jobs/compiler_build_selfcheck.json) | Build dan jalankan C/C++, Go, Rust, Java; unit test Python |
| [`ci/jobs/docker_npm_selfcheck.json`](ci/jobs/docker_npm_selfcheck.json) | Uji `npm ci/test`, build/run Docker, Docker Compose |
| [`ci/jobs/cross_platform_selfcheck.json`](ci/jobs/cross_platform_selfcheck.json) | Uji Ubuntu Linux 24.04 — ARM64, Microsoft Windows Server 2022 — x64, dan Apple macOS 15 — Apple Silicon ARM64 |
| [`ci/fixtures/`](ci/fixtures/) | Source proyek contoh publik untuk pengujian fungsional |
| [`tests/test_job_platform.py`](tests/test_job_platform.py) | Unit test executor dan hasil terstruktur |

Workflow `ci.yml` mendukung `validate`, `python_tests`, `node_tests`, `package`, dan `script`. Untuk menambah pekerjaan, Grace membuat manifest `ci/jobs/<id>.json` atau skrip `.py`/`.sh` publik yang telah direview. Tugas `node_tests` berbasis npm masih memerlukan proyek Node, sedangkan manifest Node sederhana dapat berjalan tanpa `package.json`.

**Hatchable bukan tempat pemrosesan utama:** ia hanya mengirim perintah yang diizinkan ke GitHub Actions. Endpoint dispatcher berada di proyek ZEIBAEL SYSTEM dan hanya mengizinkan akses administrator. Saat ini terdapat tiga workflow: `ci.yml` dan `artifact.yml` untuk eksekusi atas permintaan, serta `quality.yml` untuk pengujian pada perubahan kode. Workflow quality tidak ditambahkan ke jalur dispatch job biasa.

## Generic Job Executor — aktif

Grace dapat membuat **manifest pekerjaan yang direview** di `ci/jobs/<nama>.json`, lalu memicunya melalui `workflow=ci`, `task=script`, `script_id=<nama>`. Kode dispatcher Hatchable **tidak diubah** selama peningkatan GitHub Compute; versi proyek Hatchable saat ini adalah v10 (heartbeat harian). Skrip `.py` dan `.sh` yang sudah ada tetap didukung.

Contoh manifest pada [`ci/jobs/zeibael_selfcheck.json`](ci/jobs/zeibael_selfcheck.json) menjalankan dua job sekaligus, satu untuk unit test Python dan satu untuk pemeriksaan Node.js. Manifest berisi `schema=1`, daftar `jobs`, dan untuk setiap job: `id`, `runtime`, `runner`, `timeout_profile`, serta `commands` (daftar argv, **bukan shell command bebas dari input dispatch**).

**Runtime yang dikonfigurasi (18):** `python`, `node`, `go`, `rust`, `java`, `docker`, `php`, `ruby`, `dotnet`, `kotlin`, `swift`, `powershell`, `perl`, `julia`, `haskell`, `fortran`, `r`, `scala` (Docker hanya Ubuntu). Runner yang diizinkan dalam manifest tercantum pada tabel **Standar penamaan runner ZEIBAEL** di bawah, dengan nama lengkap dan label asli GitHub. **Seluruh enam profil runtime telah lolos uji smoke di Ubuntu**: Python, Node, Go, Rust, Java, dan Docker. **Build nyata** C/C++, Go, Rust, Java, pengujian npm, Docker image, Docker container, dan Docker Compose juga telah lulus. Ubuntu Linux 24.04 — ARM64, Microsoft Windows Server 2022 — x64, dan Apple macOS 15 — Apple Silicon ARM64 lolos pemeriksaan OS/arsitektur menggunakan Python; kombinasi toolchain lain pada sistem operasi tersebut belum otomatis teruji.

## Dukungan bahasa tambahan: PHP, Ruby, .NET/C#, Kotlin, Swift

Bahasa berikut dijalankan pada **standard GitHub-hosted runner yang sama**, bukan layanan berbayar atau mesin terpisah. Alat CLI memakai toolchain yang sudah tersedia dalam image runner. Untuk mengurangi kegagalan tak terduga, ZEIBAEL membatasi kombinasi baru sampai diverifikasi:

| Runtime manifest | CLI | Runner yang disetujui ZEIBAEL | Fixture smoke test |
|---|---|---|---|
| `php` | `php` | `ubuntu-24.04`, `ubuntu-24.04-arm`, `windows-2022`, `windows-11-arm`, `macos-15-intel` | [hello.php](./ci/fixtures/languages/hello.php) |
| `ruby` | `ruby` | `ubuntu-24.04`, `ubuntu-24.04-arm`, `windows-2022`, `windows-11-arm`, `macos-15-intel`, `macos-15` | [hello.rb](./ci/fixtures/languages/hello.rb) |
| `dotnet` | `dotnet` (C#/.NET) | `ubuntu-24.04`, `ubuntu-24.04-arm`, `windows-2022`, `windows-11-arm`, `macos-15-intel`, `macos-15` | [Program.cs](./ci/fixtures/languages/dotnet/Program.cs) via [ZeibaelSmoke.csproj](./ci/fixtures/languages/dotnet/ZeibaelSmoke.csproj) |
| `kotlin` | `kotlinc`, `java` (JVM) | `ubuntu-24.04`, `ubuntu-24.04-arm`, `windows-2022`, `windows-11-arm`, `macos-15-intel`, `macos-15` | [Hello.kt](./ci/fixtures/languages/Hello.kt) |
| `swift` | `swift` | `ubuntu-24.04`, `ubuntu-24.04-arm`, `macos-15-intel`, `macos-15` | [Hello.swift](./ci/fixtures/languages/Hello.swift) |

[Manifest `additional_languages_smoke`](./ci/jobs/additional_languages_smoke.json) menjalankan enam kombinasi awal. `ci/jobs/languages_platform_a.json` dan `ci/jobs/languages_platform_b.json` menguji 21 kombinasi tambahan dengan program nyata di GitHub-hosted standard runner; hasil terbaru harus dikonfirmasi dari GitHub Actions run yang tepat. PHP pada macOS Apple Silicon, Swift pada Windows, dan seluruh lima bahasa pada Ubuntu Slim masih **dibatasi internal ZEIBAEL** karena belum didukung/dibuktikan untuk konfigurasi ini. Manifest memakai batas timeout yang sama; `output_files` tetap tidak aktif secara default. Toolchain bawaan image dapat berubah ketika provider memperbarui image; periksa log untuk membedakan kegagalan lingkungan/provider dari allowlist internal ZEIBAEL.

**Hasil verifikasi lintas platform (25 Oktober 2026):** seluruh **21 dari 21 kombinasi tambahan berhasil diuji** di GitHub Actions. Totalnya **27 kombinasi runtime/runner teruji** untuk lima bahasa tambahan, termasuk enam kombinasi awal. Rinciannya: PHP (5), Ruby (6), .NET/C# (6), Kotlin JVM (6), dan Swift (4).

- [Run A — 11 kombinasi sukses](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40120314137); [Run B — 6 sukses, 4 Windows awalnya gagal](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40120319003).
- [Run Windows setelah perbaikan pertama](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40120709266): Kotlin Windows x64/ARM64 sukses, .NET Windows masih gagal karena lingkungan NuGet.
- [Run Windows .NET final #40179467267](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40179467267): kedua job **.NET Windows Server 2022 x64** dan **Windows 11 ARM64** sukses; `ZEIBAEL_DOTNET_OK`, exit code `0`; agregasi `success`. [Quality/CodeQL pada commit perbaikan](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40179455830) juga `success`.
- **Diagnosis kegagalan sebelumnya: INTERNAL ZEIBAEL**, bukan kuota GitHub. Allowlist variabel environment awalnya tidak meneruskan konfigurasi standar Windows/NuGet; sekalipun nama variabel sudah didaftarkan, Python Windows menormalisasi kunci menjadi uppercase sehingga pencocokan yang case-sensitive membuangnya. Perbaikan final menggunakan pencocokan allowlist case-insensitive, tanpa mengizinkan variabel rahasia seperti `GITHUB_TOKEN`. [PR #9](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/pull/9) digabung; **52/52 tes regresi lulus**.
- **Cakupan klaim:** uji ini membuktikan menjalankan program smoke nyata pada kombinasi runner yang disebutkan. Ini bukan bukti semua framework/beban kerja produksi atau semua kombinasi yang belum diizinkan, misalnya Swift pada Windows dan runtime baru pada `ubuntu-slim`.

**Batas yang berasal dari ZEIBAEL sendiri:** daftar kombinasi runner/bahasa dan CLI yang diizinkan, maksimal 12 perintah/job, jumlah job 20, serta durasi 10/30/120/330 menit. Jangan keliru menganggap pembatasan internal tersebut sebagai limit GitHub.

## Auto router ringan dan 7 bahasa bawaan (ZEIBAEL)

Tambahan bahasa yang bisa digunakan pada standard GitHub-hosted runners: **PowerShell, Perl, Julia, Haskell, Fortran, R, Scala**. Daftar awal bersifat terbatas dan harus dibuktikan dengan uji nyata, bukan dianggap tersedia pada semua OS.

| Bahasa | Kompiler/interpreter | Runner pilihan ZEIBAEL | Fixture smoke test |
|---|---|---|---|
| PowerShell | `pwsh` | `ubuntu-24.04` | [hello.ps1](./ci/fixtures/builtin/hello.ps1) |
| Perl | `perl` | `ubuntu-24.04` | [hello.pl](./ci/fixtures/builtin/hello.pl) |
| Julia | `julia` | `ubuntu-24.04` | [hello.jl](./ci/fixtures/builtin/hello.jl) |
| Haskell | `runghc` (GHC) | `ubuntu-24.04` | [Hello.hs](./ci/fixtures/builtin/Hello.hs) |
| Fortran | `gfortran` | `ubuntu-24.04` | [Hello.f90](./ci/fixtures/builtin/Hello.f90) |
| R | Rscript (dari instalasi image) | `windows-2022` | [hello.R](./ci/fixtures/builtin/hello.R) via [run_r.py](./ci/fixtures/builtin/run_r.py) |
| Scala | sbt + Java 21 (compiler Scala dapat diunduh sbt via repositori publik) | `windows-2022` | [ZeibaelSmoke.scala](./ci/fixtures/builtin/scala/src/main/scala/ZeibaelSmoke.scala) via [run_scala.py](./ci/fixtures/builtin/run_scala.py) |

**Verifikasi end-to-end (25 Oktober 2026): [Run #40188271356 — SUCCESS](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40188271356).** Ketujuh job menjalankan program asli dan menghasilkan penanda `ZEIBAEL_POWERSHELL_OK`, `ZEIBAEL_PERL_OK`, `ZEIBAEL_JULIA_OK`, `ZEIBAEL_HASKELL_OK`, `ZEIBAEL_FORTRAN_OK`, `ZEIBAEL_R_OK`, dan `ZEIBAEL_SCALA_OK` dengan exit code 0; plan dan agregasi JSON juga sukses. [Quality & Security pada commit pengembangan](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40188225330) sukses, 64/64 tes regresi. Scala diuji menggunakan sbt di Windows dengan Java 21; dependensi Scala diunduh secara sementara dari repositori publik dan tidak membutuhkan account berbayar. Rscript menggunakan lokasi instalasi R yang disediakan Windows runner; tidak memerlukan instalasi tambahan.

**Pemilihan otomatis tanpa server baru:** manifest publik yang ditinjau boleh menggunakan `"language": "Julia"`, `"runtime": "auto"` dan `"runner": "auto"` (atau menghilangkan kedua field yang `auto`). `scripts/runtime_router.py` menormalkan alias bahasa menjadi runtime dan memilih runner yang memang masuk allowlist lokal ZEIBAEL. Pemilihan ini deterministik, dilakukan pada tahap `plan`, dan tidak menerima perintah tak tepercaya dari dispatcher. Jika bahasa tidak tersedia, planner **gagal jelas**; tidak memasang paket sendiri, tidak mengalihkan ke provider berbayar, dan tidak menjalankan shell command bebas. [Manifest `builtin_languages_smoke`](./ci/jobs/builtin_languages_smoke.json) menjalankan ketujuh fixture pada tabel.

Grace tetap menentukan kebutuhan bahasa dari permintaan Bos dan menyiapkan manifest yang direview di repo publik. Router hanya memilih runtime+runner untuk bahasa yang sudah didukung; **ini bukan sistem yang membaca prompt alami langsung dari GitHub**. Untuk kombinasi OS lain gunakan runner eksplisit yang telah lolos pemeriksaan, bukan menebak. Batasan pemilihan merupakan **aturan ZEIBAEL**, bukan kuota GitHub.

## Standar penamaan runner ZEIBAEL

Untuk menghindari kebingungan, laporan Grace dan README menyebut **nama lengkap sistem operasi — arsitektur**, diikuti **label GitHub sebenarnya**. Semua tujuh runner sudah masuk allowlist; tabel ini tidak mengubah konfigurasi atau kapasitas runner.

| No. | Nama lengkap (untuk ditampilkan) | Label asli GitHub (untuk `runs-on`/manifest) |
|---|---|---|
| 1 | **Ubuntu Linux 24.04 — x64** | `ubuntu-24.04` |
| 2 | **Ubuntu Linux 24.04 — ARM64** | `ubuntu-24.04-arm` |
| 3 | **Microsoft Windows Server 2022 — x64** | `windows-2022` |
| 4 | **Microsoft Windows 11 — ARM64** | `windows-11-arm` |
| 5 | **Apple macOS 15 — Intel x64** | `macos-15-intel` |
| 6 | **Apple macOS 15 — Apple Silicon ARM64** | `macos-15` |
| 7 | **Ubuntu Linux Slim — x64 (container)** | `ubuntu-slim` |

**Pembedaan penting:** `runner` adalah label resmi di kolom kanan, sedangkan `id` seperti `linux_x64_1` pada manifest `capacity_20_probe.json` hanyalah **ID job pengujian lama** buatan ZEIBAEL, bukan nama atau label GitHub Runner. Riwayat run lama tetap memakai ID tersebut. Jangan mengubah nilai `runner` menjadi `linux_x64_1`; untuk job baru, pakai ID yang jelas mencerminkan Ubuntu/Windows/macOS dan selalu tampilkan label runner sebenarnya.

**Paralelisme saat ini:** maksimal 20 job dalam satu manifest, maksimal 20 dicoba paralel dalam satu run; batas GitHub Free 20 concurrent job untuk akun, dengan maksimal 5 macOS. Banyak run dapat berbagi slot; bukan 20 slot khusus per workflow. Tidak ada workflow-wide concurrency lock. **Timeout per job:** `short` (10 menit), `standard` (30 menit), `long` (120 menit), atau `extended` (330 menit), dengan batas internal perintah sedikit lebih singkat agar laporan sempat ditulis.

**Laporan:** setiap job menghasilkan `result.json` serta baris log `ZEIBAEL_RESULT_JSON=...`. Job `results` menggabungkan laporan menjadi `aggregate.json`, baris `ZEIBAEL_AGGREGATE_JSON=...`, dan GitHub Actions artifacts dengan retensi satu hari. Grace dapat membaca status/log/artifact metadata melalui GitHub Native Plugin dan menyimpan ringkasan yang sesuai di repository privat. Jangan mengirim data rahasia ke runner publik.

**Bukti integrasi:** [Run #40095281869](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40095281869) — 11 unit test Python lulus, Node berhasil, dua job matrix dan JSON gabungan. [Run #40095607051](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40095607051) — Go, Rust, Java, Docker berhasil (empat job, maksimal tiga sekaligus), serta JSON gabungan sukses. Kedua uji memakai dispatcher Hatchable yang sudah ada, tanpa mengubah konfigurasinya.

## Verifikasi end-to-end terbaru

| Kemampuan | Bukti |
|---|---|
| Build C/C++, Go, Rust, Java + 15 unit test | [Run #40096787388](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40096787388) |
| npm, Docker image, container, Docker Compose | [Run #40096861811](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40096861811) |
| Ubuntu Linux 24.04 — ARM64, Microsoft Windows Server 2022 — x64, Apple macOS 15 — Apple Silicon ARM64 | [Run #40097047606](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40097047606) |
| Negative test: job gagal harus membuat workflow dan laporan gagal | [Run #40097157009](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40097157009) — sengaja FAILURE (exit 19), perilaku benar |

**Regresi terakhir:** [16 unit test berhasil pada commit terbaru](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40097391339). Manifest negative test sementara telah dihapus setelah digunakan, sementara riwayat run dan bukti tetap tersimpan.

**Pelaporan fail-closed:** agregator mengecek jumlah laporan sesuai jumlah job yang direncanakan, mendeteksi ID job duplikat, dan mengembalikan status failure apabila ada job gagal atau laporan hilang. Laporan per-job dan aggregate JSON tetap dibuat pada kegagalan biasa; perubahan sebelum driver sempat membuat laporan masih dapat menyebabkan job failure tanpa report lengkap. Artifact hanya disimpan 1 hari.

### Output file opsional — hanya untuk job yang meminta

- Manifest pekerjaan publik yang direview boleh menambahkan `"output_files": true` pada sebuah job. Default-nya `false`, jadi **job biasa tidak menjalankan langkah upload file output**.
- Saat `true`, perintah job menulis file hasil ke folder `$ZEIBAEL_OUTPUT_DIR/files/` (di Python: `Path(os.environ["ZEIBAEL_OUTPUT_DIR"]) / "files"`). Folder tersebut adalah lokasi sementara terisolasi, bukan path arbitrary dari pengguna.
- Setelah perintah berhasil, driver memeriksa keberadaan file, **maksimal 100 file dan total 50 MB**, menolak hidden paths serta symlink. Jika output kosong atau tidak memenuhi batas, job gagal.
- File yang lolos diunggah sebagai `zeibael-output-<job_id>` di artifact GitHub Actions dengan retensi **1 hari**. `result.json` / `aggregate.json` tetap diproduksi seperti biasa.
- Data yang dikeluarkan harus **aman dipublikasikan**. Jangan mengunggah rahasia, data pelanggan, private source, atau kredensial. Pemeriksaan struktur/ukuran tidak bisa menjamin isi file bebas informasi sensitif.
- Tidak ada penambahan server, workflow, database, atau mekanisme pengarsipan permanen. Grace dapat membaca artifact yang masih berlaku dari run GitHub yang tepat.

Uji cepat: `ci/jobs/optional_output_demo.json`, job Python kecil yang menulis contoh teks publik. Untuk pekerjaan nyata, tulis hasil build ke folder `files/` yang sama dan aktifkan flag hanya jika file memang dibutuhkan.

## Batas keamanan dan penggunaan

- **Public berarti terlihat publik.** Jangan menaruh token, kredensial, kode privat, data pelanggan, maupun hasil sensitif dalam repository, input workflow, log, atau artifact.
- Runner tidak mewarisi akses Grace ke repository privat. Alur aktif **tidak memerlukan secret privat tambahan**; sumber privat tidak dicheckout otomatis ke runner.
- Gunakan runner untuk pengembangan, pengujian, dan pekerjaan CI sesuai ketentuan GitHub, **bukan** komputasi umum tanpa batas.
- Ikuti batas durasi job, konkurensi, penyimpanan, dan kebijakan penggunaan GitHub-hosted runners.
- **FREE-ONLY:** tidak mengaktifkan billing, PAYG, trial berbayar, atau fitur yang dapat menimbulkan tagihan.
- Semua pekerjaan baru dan hasilnya harus diverifikasi; jangan menganggap workflow berhasil hanya karena permintaan dispatch diterima.

## Bukti pengujian

- [CI modular dan unit test — berhasil](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/40048674561)
- [Halaman Actions](../../actions) untuk melihat status eksekusi terbaru

_Dokumentasi diverifikasi 25 Oktober 2026. Grace bertanggung jawab memilih jalur eksekusi sesuai pekerjaan, bukan meminta Bos mengingat detail workflow._

## Reliability, capacity and security (October 2026)

- `ci.yml` no longer has a workflow-wide concurrency group. Independent CI runs can use available account-level standard-runner slots together; GitHub still applies Free-plan limits. The independent ZIP packaging workflow retains its own `queue: max`.
- Manifest cap is now 20 trusted jobs with `max-parallel: 20` (not unlimited). The execution time budget is **shared by all commands** in a manifest job.
- `job_ids` are propagated from the validated job plan to the result aggregator, preventing a mismatched but equal-size report collection from being treated as success. Each run is identified by GitHub run ID.
- GitHub-managed actions are pinned to full immutable SHA commits; `.github/workflows/quality.yml` checks Python regressions and CodeQL on main.
- Optional `platform_extensions` is a fixture-based smoke test for HTTP APIs, temporary SQLite, TypeScript and PWA source contract; not a claim of Playwright or real offline E2E.
- Public artifacts expire after 1 day. Grace can archive a public-safe summary to the private registry through the connected GitHub app **when actively asked**, not by granting the public runner private tokens or doing background work.
- These changes target the free standard runners on public repositories; no billing, private code checkout or external secret stores are used.

### Optional real-browser PWA E2E

`ci/jobs/playwright_browser_smoke.json` runs **opt-in** Chromium testing with a fixed Playwright 1.56.1 package version on a public standard runner. It checks click behavior and reload while browser networking is set offline after [the fixture service worker](./ci/fixtures/web/service-worker.js) precaches the page in [the Chromium smoke test](./ci/fixtures/web/playwright_smoke.mjs). Browser installation occurs only during this explicitly dispatched job; it is not part of every CI run. The fixture is not a production app. No cloud secrets or private code are used. This job installs npm dependencies ephemerally without committing a lockfile; for an actual application, commit its package lock and replace this fixture with reproducible project tests.

### Profil kapasitas GitHub Free (20 slot)

- `ci/jobs/capacity_20_probe.json`: uji 20 job dengan tujuh label runner standard publik; dipicu hanya ketika Bos meminta audit, bukan pada setiap CI.
- Standard GitHub-hosted runners pada repository publik gratis, tetapi tunduk pada batas concurrency GitHub Free (20 total, maksimal 5 macOS), batas penggunaan yang wajar dan aturan GitHub Actions. Membuka tujuh runner **tidak** melipatgandakan slot concurrency menjadi 140.
- `ubuntu-slim` disetujui hanya untuk runtime Python `short` (10 menit) di ZEIBAEL; batas GitHub 15 menit serta keterbatasan container membuatnya tidak cocok untuk Docker dan build berat. Runner lain mengikuti timeouts standar.
- Setiap pekerjaan tetap memilih satu OS yang dibutuhkan; tidak otomatis menggandakan job di semua OS.
- Tidak ada workflow baru, billing/PAYG, deployment Hatchable atau akses privat ke runner publik.


## Intelligent Compute Router (resource-aware; FREE-ONLY)

Untuk job `ci/jobs/*.json` yang sudah direview, field `requirements` bersifat **opsional**. Manifest lama yang tidak menggunakan field ini tetap memakai runner semula. Contoh job yang meminta Linux ARM64, minimal 4 vCPU dan RAM 12 GB:

```json
{
  "schema": 1,
  "jobs": [{
    "id": "python-arm64",
    "runtime": "python",
    "runner": "auto",
    "timeout_profile": "short",
    "requirements": {
      "os": "linux",
      "arch": "arm64",
      "min_cpu": 4,
      "min_memory_gb": 12,
      "toolchains": ["python"],
      "output_mb": 0
    },
    "commands": [["python", "--version"]]
  }]
}
```

- `os`: `linux`, `windows`, `macos`; `arch`: `x64` atau `arm64`. Nilai CPU/RAM adalah kebutuhan minimum, bukan perkiraan kecepatan. `output_mb` adalah estimasi ukuran output, bukan reservasi ataupun pengukuran aktual.
- `output_mb` lebih besar dari 0 mensyaratkan `output_files: true` dan tidak boleh melebihi **batas internal ZEIBAEL 50 MB per job**. Pemeriksaan output aktual tetap dilakukan oleh `ci_driver.py`.
- Router menggunakan spesifikasi standard GitHub-hosted runners **repository publik** dan kombinasi runtime/runner yang telah diverifikasi. Informasi spesifikasi: [GitHub-hosted runners reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). **Tidak** memakai larger/paid runners, self-hosted, billing, instalasi toolchain tak disetujui, atau fallback berbayar.
- Permintaan tanpa kombinasi runner yang memenuhi syarat ditolak sebelum matrix dieksekusi: `ZEIBAEL FREE-ONLY standard runner insufficient or internally unverified`. Ini adalah **kebijakan internal ZEIBAEL**, bukan bukti GitHub kekurangan kapasitas/kuota. Untuk toolchain di luar cakupan teruji, permintaan dihentikan.
- Pilihan CPU/RAM ialah spesifikasi advertised dan dapat berubah saat GitHub memperbarui runner. Router tidak melakukan benchmark CPU/RAM langsung atau memesan resource eksklusif. Batas workflow/job, perintah, keamanan, retensi 1 hari, dan FREE-ONLY tetap berlaku.

## Automatic Failure Diagnosis

- `scripts/failure_diagnosis.py` mengklasifikasikan error substantif pertama yang dikenali: `ZEIBAEL_INTERNAL`, `USER_CODE`, `PROVIDER_LIMIT`, `TRANSIENT`, atau `UNKNOWN`. `UNKNOWN` berarti bukti belum cukup; **tidak** boleh otomatis dilabeli kesalahan provider.
- `scripts/ci_driver.py` menambahkan `diagnosis` ke `result.json` saat job gagal. `scripts/aggregate_results.py` mempertahankan field tersebut dalam `aggregate.json` dan step summary.
- `.github/workflows/failure_diagnosis.yml` berjalan **hanya ketika** CI, Quality/Security, atau Packaging selesai dengan status `failure`. Workflow read-only ini memakai kode terpercaya dari `main`, membaca job/log GitHub yang sudah terjadi (tidak menjalankan ulang), lalu membuat ringkasan dan artifact diagnosis **satu hari**. Tidak ada akses write, dispatch job, atau perubahan billing.
- Bukti diringkas dan token yang dikenal disamarkan; jangan menaruh rahasia di repo/log publik. Klasifikasi adalah heuristik konservatif, bukan diagnosis sempurna. Ketika log tidak tersedia, hasilnya `UNKNOWN`. Tidak ada auto-retry; pengecekan manual tetap diperlukan sebelum keputusan perbaikan.


## Browser Automation Engine — Chromium, Firefox, WebKit

Manifest baru yang direview: [ci/jobs/playwright_browser_smoke.json](ci/jobs/playwright_browser_smoke.json).

- Tiga job Node.js terpisah pada standard GitHub-hosted Ubuntu 24.04 x64. Masing-masing menginstal **Playwright 1.56.1** dan browser binary yang cocok melalui CLI, lalu menguji halaman **localhost** yang dihasilkan dari fixture publik repository sendiri.
- Ketiga browser: tes tampilan viewport mobile, mengisi input, klik tombol, validasi DOM, dan menulis screenshot PNG ke folder output GitHub Actions yang disetujui. Chromium juga mempertahankan uji PWA offline/service worker.
- Browser yang diizinkan: `chromium`, `firefox`, `webkit`. Tidak menerima URL, akun, cookie, atau sesi pengguna. Browser runner publik **bukan** sarana untuk memproses situs privat/login dengan kredensial.
- Screenshot diunggah **hanya saat job sukses** sebagai public-safe optional artifact; retensi satu hari. Lihat `zeibael-output-browser_chromium`, `zeibael-output-browser_firefox`, dan `zeibael-output-browser_webkit`. Dependency/binary browser dipasang sementara, tidak mengaktifkan akun atau layanan berbayar.
- Memicu hanya jika diperlukan: `workflow=ci`, `task=script`, `script_id=playwright_browser_smoke` melalui dispatcher administrator yang telah ada. Tidak ada schedule baru.

## Scientific & Data Compute — PUBLIC DATA ONLY

Manifest baru: [ci/jobs/scientific_compute_smoke.json](ci/jobs/scientific_compute_smoke.json). Implementasi: [scripts/scientific_compute.py](scripts/scientific_compute.py). Dataset: [ci/fixtures/science/public_demo_prices.csv](ci/fixtures/science/public_demo_prices.csv).

- Runtime: Python 3.12 pada standard Ubuntu GitHub-hosted. Manifest menginstal wheel open-source **NumPy 2.2.6, Pandas 2.3.3, SciPy 1.16.2** untuk satu job sementara, tanpa registrasi/billing tambahan.
- Dataset CSV diberi label **SYNTHETIC** dan tidak berasal dari data pasar, pelanggan, strategi trading privat, maupun sistem produksi.
- Hasil nyata: statistik deskriptif; Monte Carlo *seeded* dengan batas jumlah simulasi; `scipy.optimize.minimize_scalar` pada fungsi konveks contoh; backtest long/cash SMA yang memakai sinyal harga penutupan sebelumnya, memasukkan biaya + slippage **18 bps setiap perubahan posisi**, serta maksimum drawdown dan total return.
- Output dua file: `scientific_summary.json` dan `equity_curve.csv`, hanya di output artifact publik (retensi 1 hari). Input dari file fixture lokal saja—tidak ada API/market data fetch, token, order submission, atau write database.
- Pembatasan penting: demo backtest **in-sample dan sintetis**; bukan strategi tervalidasi atau dasar keputusan trading. Pengujian strategi nyata, data privat, atau integrasi broker memerlukan desain lain yang tidak melewatkan data rahasia melalui repo publik.
- Memicu: `workflow=ci`, `task=script`, `script_id=scientific_compute_smoke`. Jika dependensi tersedia di runner dan semua tes sukses, hasil dimuat melalui GitHub Actions artifact.

Kedua engine tunduk pada batas internal ZEIBAEL yang telah ada (20 job/manifest, output maksimal 50 MB/job, artifact satu hari) dan aturan FREE-ONLY. **Batas internal bukan limit resmi GitHub.** Perubahan image runner dan browser binary dapat memerlukan pengujian ulang kompatibilitas.


## Three Industrial Engineering Simulation Smoke Engines — PUBLIC FIXTURES ONLY

Manifest: [ci/jobs/industrial_simulation_smoke.json](ci/jobs/industrial_simulation_smoke.json)
Runtime: standard GitHub-hosted `ubuntu-24.04` (Linux x64) via existing `ci.yml`. Execute on demand via existing admin dispatcher with `workflow=ci`, `task=script`, `script_id=industrial_simulation_smoke`. No recurring service, no external account or billing.

| Job ID | Engine | Verified software behavior | Public artifact |
|---|---|---|---|
| `thermochemistry_cantera` | Cantera 3.2.0 Python wheel | Ideal-gas demonstration: stoichiometric methane/air `gri30.yaml`; constant-enthalpy/pressure equilibrium, temperature, energy and elemental conservation checks | `thermochemistry_summary.json` |
| `circuit_ngspice` | ngspice (Ubuntu `universe` package) | 1 kOhm / 1 µF RC transient; verify 1 ms time constant against analytical 63.2% step response, final steady state | `circuit_summary.json`, `rc_transient.csv` |
| `structural_calculix` | CalculiX CCX (Ubuntu `universe` package) | Single-element 1 × 1 × 1 mm cube subject to four nodal loads; validate total support reactions and displacement direction | `fea_summary.json`, `fea_nodal_results.dat` |

Implementation: [scripts/industrial_simulation.py](scripts/industrial_simulation.py). Input models: [ci/fixtures/industrial/](ci/fixtures/industrial/). Installer: [ci/jobs/install_industrial_solvers.sh](ci/jobs/install_industrial_solvers.sh), which only installs two explicitly reviewed Ubuntu repository packages from the standard runner and refuses unsupported OS/architecture/package names.

Artifacts opt in per job, are scanned by the existing ZEIBAEL bounded output validator (100 files / 50 MB per job **internal** ceiling, engineering manifest requests ≤3 MB per job) and expire after one day. No project secrets, customer data, industrial plant parameter files, company drawings, field readings, or proprietary models are supported by these public fixtures.

**Engineering safety**: smoke tests check that the open-source numerical solvers execute and basic reference invariants hold. The simulations are synthetic teaching and software-regression benchmarks, NOT validated process hazard analyses, combustor designs, certified electrical circuit design, structural strength calculations, mesh-converged FEA, or fitness-for-service evidence. Never use them to determine real operating pressure, tank integrity, chemical compatibility, exposure limits, protection settings or worker safety. Real designs require qualified engineers, traceable input data, independent validation, sensitivity analysis, appropriate codes and physical testing. All three use only public, committed fixture inputs.

## Public Browser — bounded HTTPS navigation (opt-in)

The existing admin-only Hatchable dispatcher may invoke `workflow=ci`, `task=script`, `script_id=public_browser` with `browser_url` (public DNS HTTPS, no query, fragment, credentials, private IP or custom port) and `browser_steps` (up to eight JSON actions: `click`/`fill` on simple selectors, `text`, `screenshot`). No browser JavaScript or arbitrary shell. Chromium uses pinned checked public IPv4 DNS; cross-origin navigation, WebSockets, non-GET/HEAD requests and service workers are blocked. Output includes `browser-result.json`, `public-page.png`, and bounded text in logs. All user inputs/logs/artifacts are PUBLIC. Never send private URLs, credentials, personal data, or secrets. Existing one-day artifact retention and FREE-ONLY public standard runner policy apply. Acceptance of a dispatch is not completion of a job.

## Extended compute engines — 15 smoke-verified public routes (2026-11-25 WIB)

[Engine routing and reference cases](docs/EXTENDED_COMPUTE_ENGINES.md) · [Runtime evidence](ci/evidence/extended_compute_2026-11-25.json) · [Run #45453112160](https://github.com/zeibaelsystem/ZEIBAEL-COMPUTE/actions/runs/45453112160). OpenFOAM, CoolProp, DWSIM headless GPL-3, SymPy, OpenCV, Tesseract, DuckDB, Polars, QuantLib, VectorBT, CPU PyTorch, CPU ONNX Runtime, OpenModelica, Gmsh and LAMMPS each have a reviewed `ci/jobs/engine_<id>.json`. Dispatch only the matching engine; `extended_compute_smoke` is the explicit full 15-engine audit. All use existing `ci.yml`, public standard Ubuntu x64 runners, public synthetic inputs and existing artifact limits. Do not use these fixtures as production engineering or trading evidence. No PaddleOCR, GPU, billing or new service is claimed. For custom cases prepare a reviewed job with appropriate validation and public-safe data.

## 90-candidate expansion — 84 verified public fixture routes

[Catalog and scoped blockers](docs/COMPUTE_EXPANSION_90.md) · [CI evidence](ci/evidence/expansion_2026-11-25.json). Existing 15 extended engines unchanged. Use verified individual manifest `engine_<id>` and existing dispatcher. Five audit batches contain only verified engines. No private input, no GPU, no paid API, no claim of production validation. Blocked candidates have no runnable manifest.

### Stage 3

See [Stage 3 capability expansion](docs/STAGE3_COMPUTE.md) for 73 reviewed public fixture routes and the bounded DAG workflow. Blocked candidates are excluded from dispatch.
