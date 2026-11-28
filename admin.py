import json
import time
import base64
import asyncio
from js import document, window, alert, confirm, localStorage, sessionStorage
from pyodide.ffi import create_proxy
from pyodide.http import pyfetch

APP_DATA = {}
ADMIN_PASS = "nanda2026"  # Ubah password ini sesuai keinginanmu


def format_rupiah(num):
    try:
        val = int(num)
    except Exception:
        val = 0
    return "Rp " + f"{val:,}".replace(",", ".")


async def load_initial_data():
    global APP_DATA
    try:
        res = await pyfetch(f"./data.json?t={int(time.time())}")
        if res.ok:
            APP_DATA = await res.json()
        else:
            alert("Gagal memuat data.json.")
            return
    except Exception as e:
        alert(f"Error memuat data.json: {e}")
        return

    store = APP_DATA.get("store", {})
    document.getElementById("setStoreName").value = store.get("store_name", "")
    document.getElementById("setOwnerName").value = store.get("owner_name", "")
    document.getElementById("setWhatsapp").value = store.get("whatsapp", "")

    loader = document.getElementById("pyLoader")
    if loader:
        loader.classList.add("hidden")

    check_admin_session()


def get_github_config():
    return {
        "owner": localStorage.getItem("gh_owner") or "",
        "repo": localStorage.getItem("gh_repo") or "",
        "token": localStorage.getItem("gh_token") or "",
    }


async def upload_file_to_github(file_obj):
    cfg = get_github_config()
    if not cfg["owner"] or not cfg["repo"] or not cfg["token"]:
        raise Exception("Username GitHub, Nama Repo, dan GitHub Token wajib diisi dulu!")

    array_buf = await file_obj.arrayBuffer()
    py_bytes = bytes(array_buf.to_py())
    b64_content = base64.b64encode(py_bytes).decode("utf-8")

    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in file_obj.name)
    file_path = f"images/{int(time.time() * 1000)}_{safe_name}"
    url = f"https://api.github.com/repos/{cfg['owner']}/{cfg['repo']}/contents/{file_path}"

    res = await pyfetch(
        url,
        method="PUT",
        headers={
            "Authorization": f"Bearer {cfg['token']}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        body=json.dumps({
            "message": f"Upload gambar {safe_name}",
            "content": b64_content,
        }),
    )
    if not res.ok:
        err_text = await res.text()
        raise Exception(f"Gagal upload gambar ke GitHub: {err_text}")

    return f"./{file_path}"


async def save_data_to_github():
    cfg = get_github_config()
    if not cfg["owner"] or not cfg["repo"] or not cfg["token"]:
        alert("Isi dulu Username GitHub, Nama Repo, dan GitHub Token di bagian atas!")
        return False

    api_url = f"https://api.github.com/repos/{cfg['owner']}/{cfg['repo']}/contents/data.json"
    headers = {
        "Authorization": f"Bearer {cfg['token']}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    }

    get_res = await pyfetch(f"{api_url}?t={int(time.time())}", method="GET", headers=headers)
    sha = None
    if get_res.ok:
        meta = await get_res.json()
        sha = meta.get("sha")

    raw_json = json.dumps(APP_DATA, indent=2, ensure_ascii=False)
    b64_json = base64.b64encode(raw_json.encode("utf-8")).decode("utf-8")

    payload = {
        "message": "Update data Nanda Store via Panel Admin Terpisah",
        "content": b64_json,
    }
    if sha:
        payload["sha"] = sha

    put_res = await pyfetch(api_url, method="PUT", headers=headers, body=json.dumps(payload))
    if not put_res.ok:
        err = await put_res.text()
        alert(f"Gagal menyimpan ke GitHub: {err}")
        return False

    return True


def check_admin_session():
    if sessionStorage.getItem("nanda_logged_in") == "true":
        document.getElementById("adminLoginBox").classList.add("hidden")
        document.getElementById("adminDashboard").classList.remove("hidden")
        cfg = get_github_config()
        document.getElementById("ghOwnerInput").value = cfg["owner"]
        document.getElementById("ghRepoInput").value = cfg["repo"]
        document.getElementById("ghTokenInput").value = cfg["token"]
        render_admin_table()
        render_admin_testi_list()
    else:
        document.getElementById("adminLoginBox").classList.remove("hidden")
        document.getElementById("adminDashboard").classList.add("hidden")


def login_admin(*args):
    pw = document.getElementById("adminPasswordInput").value
    if pw == ADMIN_PASS:
        sessionStorage.setItem("nanda_logged_in", "true")
        check_admin_session()
    else:
        alert("Password admin salah!")


def logout_admin(*args):
    sessionStorage.removeItem("nanda_logged_in")
    check_admin_session()


def save_github_credentials(*args):
    localStorage.setItem("gh_owner", document.getElementById("ghOwnerInput").value.strip())
    localStorage.setItem("gh_repo", document.getElementById("ghRepoInput").value.strip())
    localStorage.setItem("gh_token", document.getElementById("ghTokenInput").value.strip())
    alert("Koneksi GitHub tersimpan!")


def render_admin_table():
    tbody = document.getElementById("adminProductTable")
    rows = []
    for p in APP_DATA.get("products", []):
        is_sold = p.get("status") == "sold"
        badge = (
            '<span class="px-2 py-0.5 rounded font-bold bg-rose-100 text-rose-700">SOLD OUT</span>'
            if is_sold else
            '<span class="px-2 py-0.5 rounded font-bold bg-emerald-100 text-emerald-700">TERSEDIA</span>'
        )
        rows.append(f"""
        <tr>
          <td class="p-3 font-bold text-slate-800">{p['name']}</td>
          <td class="p-3">{p['category']}</td>
          <td class="p-3 font-semibold">{format_rupiah(p['price'])}</td>
          <td class="p-3">{len(p.get('images', []))} Foto</td>
          <td class="p-3">{badge}</td>
          <td class="p-3 flex flex-wrap gap-1.5">
            <button onclick="pyStartEdit({p['id']})" class="px-2.5 py-1 bg-sky-100 text-sky-700 font-bold rounded">Edit</button>
            <button onclick="pyToggleStatus({p['id']})" class="px-2.5 py-1 bg-amber-100 text-amber-800 font-bold rounded">
              {'Set Ready' if is_sold else 'Set Sold Out'}
            </button>
            <button onclick="pyDeleteProduct({p['id']})" class="px-2.5 py-1 bg-rose-100 text-rose-700 font-bold rounded">Hapus</button>
          </td>
        </tr>
        """)
    tbody.innerHTML = "".join(rows)


def render_admin_testi_list():
    container = document.getElementById("adminTestiList")
    testis = APP_DATA.get("testimonials", [])
    if not testis:
        container.innerHTML = '<p class="text-slate-400 py-3">Belum ada testimoni.</p>'
        return
    container.innerHTML = "".join([
        f"""
        <div class="py-3 flex items-center justify-between gap-3">
          <div>
            <div class="font-bold text-slate-800">{t['buyer_name']} — <span class="text-sky-600">{t['product_name']}</span></div>
            <div class="text-slate-500">"{t['review']}"</div>
          </div>
          <button onclick="pyDeleteTesti({t['id']})" class="px-2.5 py-1 bg-rose-100 text-rose-700 font-bold rounded shrink-0">Hapus</button>
        </div>
        """ for t in testis
    ])


def start_edit_product(prod_id):
    p = next((x for x in APP_DATA.get("products", []) if x["id"] == prod_id), None)
    if not p:
        return
    document.getElementById("editProductId").value = str(p["id"])
    document.getElementById("formProductTitle").textContent = f"Edit Produk: {p['name']}"
    document.getElementById("cancelEditBtn").classList.remove("hidden")
    document.getElementById("prodName").value = p["name"]
    document.getElementById("prodCategory").value = p["category"]
    document.getElementById("prodPrice").value = str(p["price"])
    document.getElementById("prodCriteria").value = p["criteria"]
    document.getElementById("prodStatus").value = p["status"]
    document.getElementById("prodSpecs").value = p["specs"]
    document.getElementById("prodImageUrls").value = "\n".join(p.get("images", []))
    window.scrollTo(0, 0)


def reset_product_form(*args):
    document.getElementById("productForm").reset()
    document.getElementById("editProductId").value = ""
    document.getElementById("formProductTitle").textContent = "+ Tambah Produk Baru"
    document.getElementById("cancelEditBtn").classList.add("hidden")


async def submit_product_form(event):
    event.preventDefault()
    btn = document.getElementById("saveProdBtn")
    btn.disabled = True
    btn.textContent = "Menyimpan ke GitHub..."

    try:
        edit_id = document.getElementById("editProductId").value.strip()
        name = document.getElementById("prodName").value.strip()
        category = document.getElementById("prodCategory").value
        price = int(document.getElementById("prodPrice").value or 0)
        criteria = document.getElementById("prodCriteria").value.strip() or "Siap Pakai • Amanah"
        status = document.getElementById("prodStatus").value
        specs = document.getElementById("prodSpecs").value.strip()

        raw_urls = document.getElementById("prodImageUrls").value.strip()
        url_list = [u.strip() for u in raw_urls.splitlines() if u.strip()]

        files = document.getElementById("prodImagesFile").files
        uploaded_paths = []
        for i in range(files.length):
            path = await upload_file_to_github(files.item(i))
            uploaded_paths.append(path)

        all_images = url_list + uploaded_paths
        if not all_images:
            all_images = ["https://images.unsplash.com/photo-1542751371-adc38448a05e?auto=format&fit=crop&w=900&q=80"]

        if edit_id:
            target_id = int(edit_id)
            for p in APP_DATA["products"]:
                if p["id"] == target_id:
                    p["name"] = name
                    p["category"] = category
                    p["price"] = price
                    p["criteria"] = criteria
                    p["status"] = status
                    p["specs"] = specs
                    p["images"] = all_images
                    break
        else:
            APP_DATA["products"].insert(0, {
                "id": int(time.time() * 1000),
                "name": name,
                "category": category,
                "criteria": criteria,
                "price": price,
                "status": status,
                "specs": specs,
                "images": all_images,
            })

        if await save_data_to_github():
            reset_product_form()
            render_admin_table()
            alert("Produk berhasil disimpan ke GitHub!")
    except Exception as e:
        alert(str(e))
    finally:
        btn.disabled = False
        btn.textContent = "Simpan Produk ke GitHub"


async def toggle_product_status(prod_id):
    for p in APP_DATA.get("products", []):
        if p["id"] == prod_id:
            p["status"] = "sold" if p.get("status") == "available" else "available"
            break
    if await save_data_to_github():
        render_admin_table()


async def delete_product(prod_id):
    if not confirm("Yakin ingin menghapus produk ini?"):
        return
    APP_DATA["products"] = [p for p in APP_DATA.get("products", []) if p["id"] != prod_id]
    if await save_data_to_github():
        render_admin_table()


async def submit_testimonial_form(event):
    event.preventDefault()
    try:
        buyer = document.getElementById("testiBuyer").value.strip()
        prod = document.getElementById("testiProduct").value.strip()
        review = document.getElementById("testiReview").value.strip()
        files = document.getElementById("testiImageFile").files

        img_path = "https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?auto=format&fit=crop&w=800&q=80"
        if files.length > 0:
            img_path = await upload_file_to_github(files.item(0))

        APP_DATA["testimonials"].insert(0, {
            "id": int(time.time() * 1000),
            "buyer_name": buyer,
            "product_name": prod,
            "review": review,
            "rating": 5,
            "date": time.strftime("%d %b %Y"),
            "image": img_path,
        })
        if await save_data_to_github():
            document.getElementById("testiForm").reset()
            render_admin_testi_list()
            alert("Testimoni berhasil ditambahkan!")
    except Exception as e:
        alert(str(e))


async def delete_testimonial(testi_id):
    if not confirm("Hapus testimoni ini?"):
        return
    APP_DATA["testimonials"] = [t for t in APP_DATA.get("testimonials", []) if t["id"] != testi_id]
    if await save_data_to_github():
        render_admin_testi_list()


async def save_store_settings(*args):
    APP_DATA["store"]["store_name"] = document.getElementById("setStoreName").value.strip()
    APP_DATA["store"]["owner_name"] = document.getElementById("setOwnerName").value.strip()
    APP_DATA["store"]["whatsapp"] = document.getElementById("setWhatsapp").value.strip()
    if await save_data_to_github():
        alert("Pengaturan toko berhasil disimpan!")


window.pyLoginAdmin = create_proxy(login_admin)
window.pyLogoutAdmin = create_proxy(logout_admin)
window.pySaveGithubCreds = create_proxy(save_github_credentials)
window.pyStartEdit = create_proxy(start_edit_product)
window.pyResetForm = create_proxy(reset_product_form)
window.pySubmitProduct = create_proxy(submit_product_form)
window.pyToggleStatus = create_proxy(toggle_product_status)
window.pyDeleteProduct = create_proxy(delete_product)
window.pySubmitTesti = create_proxy(submit_testimonial_form)
window.pyDeleteTesti = create_proxy(delete_testimonial)
window.pySaveSettings = create_proxy(save_store_settings)

asyncio.ensure_future(load_initial_data())
