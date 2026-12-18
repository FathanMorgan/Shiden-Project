# Cek Subdomain Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Shiden mendeteksi nama brand di subdomain, mengecek reputasi host subdomain di VirusTotal, dan punya tab Subdomain yang menampilkan daftar subdomain dari crt.sh.

**Architecture:** Fitur 1 adalah modul murni `brand_check.py`. Hasilnya masuk ke `scorer.score()` lewat parameter baru. Fitur 2 menambah `virustotal.check_domains()`, yang memakai sisa kuota per cek di `reputation.check_all()`. Fitur 3 menambah modul `subdomains.py` (crt.sh), fungsi `reputation.check_subdomains()`, dan cabang `kind == "subdomain"` di router. Semua hasil tampil di `result.html` yang sudah ada.

**Tech Stack:** Python 3.12, FastAPI, Jinja2, httpx, tldextract, pytest (httpx.MockTransport).

**Spec:** `docs/superpowers/specs/2026-12-18-subdomain-design.md`

## Global Constraints

- Lingkungan Windows. Jalankan test dengan `venv\Scripts\activate` lalu `pytest`.
- Semua API luar (VirusTotal, crt.sh, WHOIS, Gemini, Telegram) di-mock di test.
- Server tidak pernah membuka URL atau subdomain. Domain hanya dikirim ke VirusTotal dan crt.sh.
- `tldextract` selalu dipakai dengan `TLDExtract(suffix_list_urls=())` (daftar suffix bawaan, tanpa unduhan).
- Template mengikuti `docs/DESIGN.md` dan larangan desain "AI slop". Ikon dari pixelarticons (MIT).
- String UI baru masuk `app/i18n.py` untuk `id` dan `en`. `test_strings_same_keys` harus tetap lulus.
- Nama sinyal di `scorer.py` berbahasa Indonesia.
- Commit berbahasa Indonesia, format `Fase 6: ...`, **tanpa** `Co-Authored-By` atau atribusi Claude lain.
- Jangan membaca, mencetak, atau meng-commit `.env`.
- Kuota VirusTotal per cek tetap `virustotal.MAX_REQUESTS = 4`, dengan urutan URL, lalu IP, lalu host.

## Review Focus

1. Host huruf besar atau berakhiran titik (`LOGIN.BCA.CO.ID.akun-aman.xyz.`) tetap terdeteksi. Test ada di Task 1.
2. Subdomain resmi (`m.klikbca.com`, `docs.google.com`, `www.bca.co.id`) dan brand yang hanya ada di domain induk (`bca-promo.xyz`) tidak ditandai. Test ada di Task 1.
3. Pesan dengan 3 URL tidak memicu request host ke VirusTotal. Test ada di Task 3.
4. crt.sh mengembalikan `[]`, HTML, status 502, atau timeout: halaman tetap 200 dan menampilkan "0" atau pesan error, bukan crash. Test ada di Task 4 dan Task 5.
5. Input tab Subdomain berupa URL, `*.domain`, IP, `%`, atau `_` dinormalisasi atau ditolak sebelum dikirim ke crt.sh. Test ada di Task 4.

---

### Task 1: Modul deteksi brand di subdomain

**Files:**
- Create: `app/services/brand_check.py`
- Test: `tests/test_brand_check.py`

**Interfaces:**
- Produces:
  - `BRANDS: dict[str, dict]`, dengan key nama tampilan dan value `{"tokens": tuple[str, ...], "domains": tuple[str, ...]}`. Contoh: `"BCA": {"tokens": ("bca", "klikbca"), "domains": ("bca.co.id", "klikbca.com")}`.
  - `subdomain(host: str) -> str`: bagian subdomain dari host, huruf kecil, tanpa titik di akhir. `""` kalau tidak ada.
  - `impersonations(hosts: list[str]) -> list[dict]`: satu entri `{"host", "brand", "registered"}` per host yang kena, unik per host, urut sesuai input.

- [ ] **Step 1: Tulis test yang gagal**

```python
from app.services.brand_check import impersonations, subdomain

def test_brand_in_subdomain_of_other_domain():
    assert impersonations(["login.bca.co.id.akun-aman.xyz"]) == [
        {"host": "login.bca.co.id.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"}]

def test_case_and_trailing_dot():
    [hit] = impersonations(["LOGIN.BCA.CO.ID.akun-aman.xyz."])
    assert hit["brand"] == "BCA" and hit["registered"] == "akun-aman.xyz"

def test_hyphen_token():
    assert impersonations(["paypal-verify.secure-id.com"])[0]["brand"] == "PayPal"

def test_official_and_parent_domain_not_flagged():
    assert impersonations(["m.klikbca.com", "docs.google.com", "www.bca.co.id", "bca-promo.xyz", "bca.co.id"]) == []

def test_dedup_and_jnt_token():
    hosts = ["jnt.paket-kirim.com", "jnt.paket-kirim.com"]
    assert len(impersonations(hosts)) == 1

def test_generic_pos_not_a_token():
    assert impersonations(["pos.toko-kita.com"]) == []

def test_subdomain_helper():
    assert subdomain("a.b.akun-aman.xyz") == "a.b" and subdomain("akun-aman.xyz") == ""
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `pytest tests/test_brand_check.py -v`
Expected: FAIL, `ModuleNotFoundError: app.services.brand_check`

- [ ] **Step 3: Implementasikan `brand_check.py`**

- Daftar brand dan aturan token mengikuti spec (fitur 1 dan keputusan 3–4).
- Domain resmi wajib mencakup domain utama per negara yang umum (misalnya `google.com`, `google.co.id`, `googleusercontent.com`, `live.com`, `microsoftonline.com`), supaya `test_official_and_parent_domain_not_flagged` lulus.
- Cara mencocokkan:
  1. Host diubah ke huruf kecil, lalu titik di akhir dibuang.
  2. Ambil `ext = _tld(host)`.
  3. Token adalah `re.split(r"[.-]", ext.subdomain)`.
  4. Host kena kalau ada token di `tokens` sebuah brand, dan `ext.top_domain_under_public_suffix` tidak ada di `domains` brand itu.
  5. Brand pertama yang cocok dipakai.

- [ ] **Step 4: Jalankan test, pastikan lulus**

Run: `pytest tests/test_brand_check.py -v`
Expected: semua PASS

---

### Task 2: Sinyal brand di skor dan halaman hasil

**Files:**
- Modify: `app/services/scorer.py` (signature `score`, list `checks`)
- Modify: `app/routers/analyze.py` (dict `result`)
- Modify: `app/templates/result.html` (bagian ringkasan dekat `rep.virustotal_ip`)
- Modify: `app/i18n.py`
- Modify: `docs/ROADMAP.md` (tabel "Bobot skor", bagian baru "Rencana berikutnya: Cek subdomain")
- Test: `tests/test_scorer.py`, `tests/test_api.py`

**Interfaces:**
- Consumes: `brand_check.impersonations(hosts)` dari Task 1.
- Produces:
  - `score(iocs, reputation, ai_risk=None, attachments=(), email_auth_failed=False, impersonation: list[dict] = ())`.
  - `result["impersonation"]: list[dict]`.
  - Key i18n `impersonation_title` dan `impersonation_line`. `impersonation_line` adalah template string `"Nama {brand} dipakai di subdomain {registered}, yang bukan domain resmi {brand}"`, diformat di Jinja dengan `.format(...)`.

- [ ] **Step 1: Tulis test yang gagal**

```python
# tests/test_scorer.py
def test_brand_in_subdomain_signal():
    hit = [{"host": "bca.co.id.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"}]
    r = score(NO_IOC, CLEAN, impersonation=hit * 2)
    assert points(r) == {"Nama brand dipakai di subdomain domain lain": 25} and r["label"] == "Aman"

# tests/test_api.py
def test_brand_impersonation_shown(mocked):
    r = client.post("/api/analyze", data={"kind": "link", "url": "https://login.bca.co.id.akun-aman.xyz/masuk"})
    assert r.status_code == 200
    assert "Nama BCA dipakai di subdomain akun-aman[.]xyz" in r.text
    assert mocked["sent"][0]["impersonation"][0]["brand"] == "BCA"
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `pytest tests/test_scorer.py::test_brand_in_subdomain_signal tests/test_api.py::test_brand_impersonation_shown -v`
Expected: FAIL (`unexpected keyword argument 'impersonation'`, lalu teks tidak ditemukan)

- [ ] **Step 3: Implementasikan**

- `scorer.py`: tambahkan baris di `checks`: `(bool(impersonation), "Nama brand dipakai di subdomain domain lain", 25)`.
- `analyze.py`: setelah `iocs` dan `rep` ada (semua cabang), hitung `impersonation = brand_check.impersonations(iocs["domains"])`. Simpan sebagai `result["impersonation"]`, lalu teruskan ke `score(...)`.
- `result.html`: kalau `r.impersonation` ada, tampilkan bagian `t.impersonation_title` berisi satu baris per entri. Domain induk di-render dengan filter `defang`, mengikuti pola bagian `ip_title`. Tambahkan juga baris `("BRAND", r.impersonation or [])` di `checks` Mode Teknis, dengan format `host | defang: brand`.
- ROADMAP:
  - Tambah baris `| Nama brand dipakai di subdomain domain lain | +25 |` di tabel bobot.
  - Buat bagian "Rencana berikutnya: Cek subdomain" dengan tiga checklist (fitur 1–3). Centang fitur 1.

- [ ] **Step 4: Jalankan seluruh test**

Run: `pytest`
Expected: semua PASS (138 test lama + test baru)

- [ ] **Step 5: Commit**

```bash
git add app/services/brand_check.py app/services/scorer.py app/routers/analyze.py app/templates/result.html app/i18n.py docs/ROADMAP.md tests/test_brand_check.py tests/test_scorer.py tests/test_api.py
git commit -m "Fase 6: deteksi nama brand di subdomain domain lain (+25)"
```

---

### Task 3: Reputasi host subdomain di VirusTotal

**Files:**
- Modify: `app/services/virustotal.py` (fungsi baru setelah `check_ips`)
- Modify: `app/services/reputation.py` (`check_all`)
- Modify: `app/services/scorer.py` (list `vt`)
- Modify: `app/templates/result.html` (ringkasan + baris `VIRUSTOTAL HOST` di `checks` Mode Teknis)
- Modify: `app/i18n.py`, `docs/ROADMAP.md` (centang fitur 2)
- Test: `tests/test_reputation.py`, `tests/test_scorer.py`, `tests/test_api.py`

**Interfaces:**
- Consumes: `brand_check.subdomain(host)` dari Task 1.
- Produces:
  - `virustotal.check_domains(hosts: list[str], limit: int = MAX_REQUESTS, client: httpx.AsyncClient | None = None) -> list[dict]`. Memakai `_lookup(c, "domains/" + host, "domain", host, key)`. Tanpa key, hasilnya `{"domain", "error": "VT_API_KEY belum diisi"}`. Tidak pernah raise.
  - `reputation.check_all()` menambah key `"virustotal_domain"`.
  - Key i18n `host_title`.

- [ ] **Step 1: Tulis test yang gagal**

```python
# tests/test_reputation.py
def test_vt_domain_lookup_path():
    seen = []
    def handler(req):
        seen.append(req.url.path); return vt_ok(malicious=4)
    [res] = asyncio.run(virustotal.check_domains(["login.akun-aman.xyz"], client=mock_client(handler)))
    assert seen == ["/api/v3/domains/login.akun-aman.xyz"] and res["domain"] == "login.akun-aman.xyz" and res["malicious"] == 4

def test_check_all_hosts_use_leftover_quota(monkeypatch):
    calls = {}
    async def fake(name):
        async def f(items, *a, limit=None, **k):
            calls[name] = (list(items), limit); return []
        return f
    # patch check_urls, check_ips, check_domains, safebrowsing.check_urls, domain_age.check_domains
    ...
    iocs = {"urls": ["http://a.x.com/1"], "domains": ["a.x.com", "www.y.com", "z.com"], "ips": ["8.8.8.8"]}
    asyncio.run(reputation.check_all(iocs))
    assert calls["domains"] == (["a.x.com"], 2)  # 4 - 1 URL - 1 IP publik; www dan tanpa subdomain dilewati

def test_check_all_three_urls_no_host_quota(monkeypatch):
    # 3 URL -> limit host 0
    ...
    assert calls["domains"][1] == 0

# tests/test_scorer.py
def test_virustotal_domain_counts_as_virustotal_signal():
    rep = {**CLEAN, "virustotal_domain": [{"domain": "a.x.com", "malicious": 5}]}
    assert points(score(NO_IOC, rep)) == {"VirusTotal: 3 engine atau lebih menandai malicious": 35}
```

`...` adalah monkeypatch fungsi yang sama dengan pola `fake`, ditulis oleh implementer. Assertion-nya sudah ditetapkan di atas.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `pytest tests/test_reputation.py tests/test_scorer.py -v`
Expected: FAIL, `AttributeError: check_domains`

- [ ] **Step 3: Implementasikan**

- Di `reputation.check_all`:
  - `hosts = [d for d in iocs["domains"] if brand_check.subdomain(d) not in ("", "www")]`
  - `ip_slots = max(MAX_REQUESTS - len(urls), 0)`
  - `n_ip = min(sum(virustotal._is_public(ip) for ip in iocs["ips"]), ip_slots)`
  - `host_limit = max(ip_slots - n_ip, 0)`
  - Panggil `check_domains(hosts, limit=host_limit)` di `asyncio.gather` yang sama.
- `check_domains` memotong `hosts[:max(limit, 0)]`, lalu memeriksanya berurutan (bukan paralel), seperti `check_urls`.
- `scorer.py`: `vt = [*virustotal, *virustotal_ip, *virustotal_domain]`.
- `result.html`: bagian ringkasan `t.host_title` dan baris Mode Teknis `("VIRUSTOTAL HOST", rep.virustotal_domain or [])`, dengan format `domain | defang: m/total malicious`, `t.not_found`, atau error.

- [ ] **Step 4: Jalankan seluruh test**

Run: `pytest`
Expected: semua PASS

- [ ] **Step 5: Commit**

```bash
git add app/services/virustotal.py app/services/reputation.py app/services/scorer.py app/templates/result.html app/i18n.py docs/ROADMAP.md tests/
git commit -m "Fase 6: cek reputasi host subdomain lewat VirusTotal dari sisa kuota"
```

---

### Task 4: Modul crt.sh

**Files:**
- Create: `app/services/subdomains.py`
- Test: `tests/test_subdomains.py`

**Interfaces:**
- Consumes: `brand_check.impersonations` dari Task 1.
- Produces:
  - `normalize(raw: str) -> str`: domain induk yang valid, atau `""`.
    - Buang spasi, skema, path, dan awalan `*.`.
    - Ambil `top_domain_under_public_suffix`.
    - Tolak kalau tidak cocok dengan `^[a-z0-9.-]{1,253}$` atau kalau berupa IP.
  - `async lookup(domain: str, client: httpx.AsyncClient | None = None) -> dict`. Hasil sukses: `{"domain", "total": int, "names": [{"name": str, "first_seen": "YYYY-MM-DD"}], "flagged": list[dict]}`. Hasil gagal: `{"domain", "error": str}`. Tidak pernah raise.
  - Konstanta: `CRT_URL = "https://crt.sh/"`, `MAX_NAMES = 100`, `MAX_BYTES = 10 * 1024 * 1024`, `TIMEOUT = 20`, `CACHE_TTL = 3600`.

- [ ] **Step 1: Tulis test yang gagal**

```python
CRT = [
    {"name_value": "*.akun-aman.xyz\nlogin.bca.co.id.akun-aman.xyz", "not_before": "2026-12-10T00:00:00"},
    {"name_value": "mail.akun-aman.xyz", "not_before": "2026-11-02T00:00:00"},
    {"name_value": "MAIL.akun-aman.xyz", "not_before": "2026-10-01T00:00:00"},
    {"name_value": "evil.other.com", "not_before": "2026-12-01T00:00:00"},
]

@pytest.mark.parametrize("raw,expected", [
    ("https://login.bca.co.id/path", "bca.co.id"), ("*.bca.co.id", "bca.co.id"), ("  Akun-Aman.XYZ ", "akun-aman.xyz"),
    ("8.8.8.8", ""), ("bca.co.id%", ""), ("a_b.com", ""), ("bukan domain", ""), ("", "")])
def test_normalize(raw, expected):
    assert subdomains.normalize(raw) == expected

def test_lookup_parses_dedups_sorts_and_flags():
    seen = []
    def handler(req):
        seen.append(req.url); return httpx.Response(200, json=CRT)
    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(handler)))
    assert seen[0].host == "crt.sh" and seen[0].params["q"] == "%.akun-aman.xyz" and seen[0].params["output"] == "json"
    assert r["total"] == 3
    assert r["names"] == [
        {"name": "login.bca.co.id.akun-aman.xyz", "first_seen": "2026-12-10"},
        {"name": "akun-aman.xyz", "first_seen": "2026-12-10"},
        {"name": "mail.akun-aman.xyz", "first_seen": "2026-10-01"}]
    assert r["flagged"][0]["brand"] == "BCA"

def test_lookup_caps_names_and_caches(): ...   # 150 nama -> names 100, total 150; panggilan kedua tidak memanggil handler
def test_lookup_empty(): ...                    # [] -> {"domain", "total": 0, "names": [], "flagged": []}

@pytest.mark.parametrize("resp", [httpx.Response(502), httpx.Response(200, text="<html>")])
def test_lookup_errors(resp):
    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(lambda req: resp)))
    assert r == {"domain": "akun-aman.xyz", "error": "crt.sh tidak bisa dihubungi, coba lagi nanti"}

def test_lookup_timeout(): ...   # handler raise httpx.ReadTimeout -> error yang sama
def test_lookup_too_big(monkeypatch):
    monkeypatch.setattr(subdomains, "MAX_BYTES", 10)
    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(lambda req: httpx.Response(200, json=CRT))))
    assert r["error"] == "Terlalu banyak data dari crt.sh"
```

Catatan urutan nama: urutkan menurut `first_seen` terbaru, dan kalau tanggalnya sama, menurut nama secara menurun. Nama yang sama memakai `not_before` paling awal. Wildcard `*.akun-aman.xyz` dibaca sebagai `akun-aman.xyz` (domain induk ikut dihitung). `evil.other.com` dibuang karena tidak berakhiran `.akun-aman.xyz` dan tidak sama dengan domainnya. Cache dikosongkan di fixture `autouse`.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `pytest tests/test_subdomains.py -v`
Expected: FAIL, `ModuleNotFoundError`

- [ ] **Step 3: Implementasikan `subdomains.py`**

- Pakai `client.stream("GET", CRT_URL, params={"q": f"%.{domain}", "output": "json"}, timeout=TIMEOUT)`.
- Jumlahkan byte dari `aiter_bytes()`. Kalau melewati `MAX_BYTES`, hentikan dan kembalikan error "Terlalu banyak data dari crt.sh".
- `httpx.HTTPError`, status bukan 200, dan `ValueError` saat JSON di-parse menghasilkan error "crt.sh tidak bisa dihubungi, coba lagi nanti".
- `flagged = brand_check.impersonations(semua nama, sebelum dipotong)`.
- Cache disimpan di `_cache: dict[str, tuple[float, dict]]` dengan komentar `# shortcut: cache di memori proses, hilang saat restart; ganti ke Redis kalau worker lebih dari satu.` Hanya hasil sukses yang di-cache.

- [ ] **Step 4: Jalankan test, pastikan lulus**

Run: `pytest tests/test_subdomains.py -v`
Expected: semua PASS

---

### Task 5: Tab Subdomain di web app

**Files:**
- Modify: `app/services/reputation.py` (fungsi baru `check_subdomains`)
- Modify: `app/routers/analyze.py` (parameter form `domain`, cabang `kind == "subdomain"`)
- Modify: `app/templates/index.html` (daftar tab, panel baru dengan pola panel IP)
- Modify: `app/templates/result.html` (blok AI, bagian daftar subdomain, baris `CRT.SH` di Mode Teknis)
- Modify: `app/services/notifier.py:93-94`
- Modify: `app/i18n.py`, `docs/ROADMAP.md` (centang fitur 3), `CLAUDE.md` (Status dan Langkah berikutnya)
- Create: `app/static/icons/<ikon>.svg` (dari pixelarticons, misalnya `list` atau `sitemap`, mana yang tersedia)
- Create: `Shiden_Testfile/6_subdomain/`, bagian 5 di `Shiden_Testfile/PANDUAN.md`
- Test: `tests/test_reputation.py`, `tests/test_api.py`, `tests/test_notifier.py`

**Interfaces:**
- Consumes:
  - `subdomains.normalize` dan `subdomains.lookup` dari Task 4.
  - `virustotal.check_domains` dari Task 3.
  - `domain_age.check_domains`.
- Produces:
  - `reputation.check_subdomains(domain: str) -> dict`. Hasilnya `{"virustotal": [], "virustotal_ip": [], "virustotal_domain": [...], "safebrowsing": {}, "domain_age": [...], "crtsh": {...}}`. Ketiga cek dijalankan lewat `asyncio.gather`, dengan `check_domains([domain], limit=1)`.
  - Untuk `kind == "subdomain"`:
    - `inp["text"] = domain`
    - `iocs = {"urls": [], "domains": [domain], "ips": []}`
    - `ai = {"skipped": True}`
    - `impersonation = rep["crtsh"].get("flagged", [])`. Ini menggantikan perhitungan Task 2 (`impersonations(iocs["domains"])`) khusus untuk cabang ini.
    - `score(..., ai_risk=None)`
  - Key i18n:
    - Form: `tab_subdomain`, `subdomain_label`, `subdomain_placeholder`, `subdomain_hint`.
    - Error input: `subdomain_none`.
    - Hasil: `subdomain_title`, `subdomain_found` (template `"{n} ditemukan, sumber crt.sh"`), `subdomain_more` (template `"menampilkan 100 terbaru dari {n}"`), `brand_flag`, `ai_skipped`.

- [ ] **Step 1: Tulis test yang gagal**

```python
# tests/test_api.py
@pytest.fixture
def sub_rep(monkeypatch):
    calls = []
    async def fake(domain):
        calls.append(domain)
        return {**CLEAN, "virustotal_ip": [], "virustotal_domain": [], "crtsh": {"domain": domain, "total": 2,
                "names": [{"name": "login.bca.co.id.akun-aman.xyz", "first_seen": "2026-12-10"},
                          {"name": "mail.akun-aman.xyz", "first_seen": "2026-11-02"}],
                "flagged": [{"host": "login.bca.co.id.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"}]}}
    monkeypatch.setattr(reputation, "check_subdomains", fake)
    return calls

def test_subdomain_tab(mocked, sub_rep):
    assert 'data-tab="subdomain"' in client.get("/").text
    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "https://login.akun-aman.xyz/x"})
    assert r.status_code == 200 and sub_rep == ["akun-aman.xyz"]
    assert not mocked["ai"]  # Gemini tidak dipanggil
    assert "mail[.]akun-aman[.]xyz" in r.text and "2026-11-02" in r.text
    assert 'aria-valuenow="25"' in r.text  # hanya sinyal brand
    assert mocked["sent"][0]["input"] == {"kind": "subdomain", "text": "akun-aman.xyz"}

def test_subdomain_tab_rejects_invalid(mocked, sub_rep):
    for bad in ("8.8.8.8", "bca.co.id%", ""):
        assert client.post("/api/analyze", data={"kind": "subdomain", "domain": bad}).status_code == 400
    assert not sub_rep

def test_subdomain_tab_crtsh_error(mocked, monkeypatch):
    async def fake(domain):
        return {**CLEAN, "virustotal_domain": [], "crtsh": {"domain": domain, "error": "crt.sh tidak bisa dihubungi, coba lagi nanti"}}
    monkeypatch.setattr(reputation, "check_subdomains", fake)
    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "akun-aman.xyz"})
    assert r.status_code == 200 and "crt.sh tidak bisa dihubungi" in r.text

# tests/test_notifier.py
def test_summary_ai_skipped():   # result dengan ai={"skipped": True} -> baris "AI: tidak dipakai (tab Subdomain)"
    ...

# tests/test_reputation.py
def test_check_subdomains_runs_three_checks(monkeypatch):
    # patch subdomains.lookup, virustotal.check_domains, domain_age.check_domains
    # assert check_domains dipanggil dengan (["akun-aman.xyz"], limit=1) dan key "crtsh" ada
    ...
```

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `pytest tests/test_api.py tests/test_notifier.py tests/test_reputation.py -v`
Expected: FAIL (tab tidak ada, `check_subdomains` tidak ada)

- [ ] **Step 3: Implementasikan**

- `index.html`:
  - Tambah `("subdomain", "<ikon>")` ke daftar tab setelah `ip`.
  - Panel baru mengikuti pola panel IP: `name="domain"`, `inputmode="url"`, `t.subdomain_hint` berbunyi "Shiden tidak membuka domain ini. Daftar diambil dari log sertifikat publik crt.sh."
  - `app.js` sudah generik, jadi tidak perlu diubah. Pastikan 6 tab tetap muat di layar HP (label sudah `sr-only` di layar kecil).
- `result.html`:
  - Blok AI menjadi `{% if ai.skipped %}<p>{{ t.ai_skipped }}</p>{% elif ai.error %}...`.
  - Baris "AI" di Mode Teknis juga menangani `skipped`.
  - Bagian `t.subdomain_title`: tampilkan `subdomain_found`, `subdomain_more` kalau `total > 100`, lalu daftar `name | defang` dan `first_seen`. Nama yang ada di `flagged` diberi `t.brand_flag`. Kalau `crtsh.error`, tampilkan error itu.
- `notifier.py`: `"AI: tidak dipakai (tab Subdomain)"` kalau `ai.get("skipped")`.
- `Shiden_Testfile/6_subdomain/` berisi:
  - satu pesan dengan link brand di subdomain;
  - satu pesan dengan subdomain resmi (tidak boleh kena);
  - `daftar_domain.txt` untuk tab Subdomain.
- PANDUAN bagian 5 berisi kunci jawaban, mengikuti pola bagian 4.

- [ ] **Step 4: Jalankan seluruh test**

Run: `pytest`
Expected: semua PASS

- [ ] **Step 5: Cek manual di browser**

Run: `uvicorn app.main:app --reload`, lalu buka http://127.0.0.1:8000.

Hasil yang diharapkan:
- Tab Subdomain tampil di desktop dan lebar 375 px.
- Input `klikbca.com` menampilkan daftar dari crt.sh tanpa error.
- Link `login.bca.co.id.akun-aman.xyz` di tab Link menampilkan peringatan brand.

- [ ] **Step 6: Commit**

```bash
git add app/ tests/ docs/ROADMAP.md CLAUDE.md Shiden_Testfile/
git commit -m "Fase 6: tab Subdomain, daftar subdomain dari crt.sh, bahan uji 6_subdomain"
```
