from app.services.brand_check import impersonations, subdomain


def test_brand_in_subdomain_of_other_domain():
    assert impersonations(["login.bca.co.id.akun-aman.xyz"]) == [
        {"host": "login.bca.co.id.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"}
    ]


def test_case_and_trailing_dot():
    [hit] = impersonations(["LOGIN.BCA.CO.ID.akun-aman.xyz."])
    assert hit["brand"] == "BCA" and hit["registered"] == "akun-aman.xyz"


def test_hyphen_token():
    assert impersonations(["paypal-verify.secure-id.com"])[0]["brand"] == "PayPal"


def test_official_and_parent_domain_not_flagged():
    hosts = ["m.klikbca.com", "docs.google.com", "accounts.google.co.id", "www.bca.co.id", "bca-promo.xyz", "bca.co.id"]
    assert impersonations(hosts) == []


def test_dedup_and_jnt_token():
    assert impersonations(["jnt.paket-kirim.com", "jnt.paket-kirim.com"]) == [
        {"host": "jnt.paket-kirim.com", "brand": "J&T", "registered": "paket-kirim.com"}
    ]


def test_generic_pos_not_a_token():
    assert impersonations(["pos.toko-kita.com"]) == []
    assert impersonations(["posindonesia.lacak-paket.com"])[0]["brand"] == "Pos Indonesia"


def test_subdomain_helper():
    assert subdomain("a.b.akun-aman.xyz") == "a.b"
    assert subdomain("akun-aman.xyz") == ""
    assert subdomain("WWW.Akun-Aman.xyz.") == "www"


def test_outlook_webmail_of_other_org_not_flagged():
    assert impersonations(["outlook.ui.ac.id"]) == []
