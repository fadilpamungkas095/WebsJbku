import time
import asyncio
from urllib.parse import quote
from js import document, window, alert
from pyodide.ffi import create_proxy
from pyodide.http import pyfetch

APP_DATA = {}
SELECTED_CATEGORY = "ALL"


def format_rupiah(num):
    try:
        val = int(num)
    except Exception:
        val = 0
    return "Rp " + f"{val:,}".replace(",", ".")


def build_wa_url(product):
    store = APP_DATA.get("store", {})
    phone = "".join(ch for ch in str(store.get("whatsapp", "62895331277261")) if ch.isdigit())
    owner = store.get("owner_name", "Fadhil Herliyananda")
    store_name = store.get("store_name", "Nanda Store")
    msg = (
        f"Halo Bang {owner}, saya mau membeli produk *{product['name']}* "
        f"({product['criteria']}) dengan harga *{format_rupiah(product['price'])}* "
        f"yang ada di gambar website {store_name}, Bang. Apakah stoknya masih tersedia?"
    )
    return f"https://wa.me/{phone}?text={quote(msg)}"


def sync_header_info():
    store = APP_DATA.get("store", {})
    document.getElementById("top-owner-name").textContent = store.get("owner_name", "Fadhil Herliyananda")
    document.getElementById("nav-store-name").textContent = store.get("store_name", "Nanda Store")
    document.getElementById("nav-owner-name").textContent = store.get("owner_name", "Fadhil Herliyananda")
    document.getElementById("hero-tagline").textContent = store.get("tagline", "")
    document.getElementById("top-rating").textContent = f"{store.get('rating', '4.9')}/5.0"
    document.getElementById("top-reviews").textContent = f"({store.get('total_reviews', 348)} Ulasan)"
    document.getElementById("footer-store-info").textContent = (
        f"{store.get('store_name', 'Nanda Store')} — Dikelola Resmi oleh {store.get('owner_name', 'Fadhil Herliyananda')}"
    )

    wa_phone = "".join(ch for ch in str(store.get("whatsapp", "62895331277261")) if ch.isdigit())
    wa_intro = quote(f"Halo Bang {store.get('owner_name', 'Fadhil')}, saya melihat portofolio dan katalog di website {store.get('store_name', 'Nanda Store')}.")
    document.getElementById("portfolioWaLink").href = f"https://wa.me/{wa_phone}?text={wa_intro}"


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
        alert(f"Error memuat katalog: {e}")
        return

    sync_header_info()
    render_catalog()
    render_portfolio()
    loader = document.getElementById("pyLoader")
    if loader:
        loader.classList.add("hidden")


def switch_tab(tab_name):
    sections = document.querySelectorAll(".tab-section")
    for i in range(sections.length):
        sections.item(i).classList.add("hidden")
    document.getElementById(f"section-{tab_name}").classList.remove("hidden")

    btns = document.querySelectorAll(".tab-btn")
    for i in range(btns.length):
        btn = btns.item(i)
        btn.className = "tab-btn px-3.5 py-2 rounded-lg text-xs sm:text-sm font-semibold text-slate-600 hover:bg-slate-100 transition"

    active_btn = document.getElementById(f"tab-btn-{tab_name}")
    if active_btn:
        active_btn.className = "tab-btn px-3.5 py-2 rounded-lg text-xs sm:text-sm font-bold bg-sky-500 text-white transition"

    if tab_name == "statistik":
        render_statistics()
    elif tab_name == "testimoni":
        render_testimonials()
    elif tab_name == "portofolio":
        render_portfolio()


def set_category(cat):
    global SELECTED_CATEGORY
    SELECTED_CATEGORY = cat
    pills = document.querySelectorAll(".cat-pill")
    for i in range(pills.length):
        pill = pills.item(i)
        if pill.getAttribute("data-cat") == cat:
            pill.className = "cat-pill px-3.5 py-1.5 rounded-lg text-xs font-bold bg-sky-500 text-white"
        else:
            pill.className = "cat-pill px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 text-slate-700 hover:bg-slate-200"
    render_catalog()


def render_catalog(*args):
    grid = document.getElementById("productGrid")
    query = document.getElementById("searchInput").value.lower().strip()
    status_filter = document.getElementById("statusFilter").value
    products = APP_DATA.get("products", [])

    filtered = []
    for p in products:
        match_cat = SELECTED_CATEGORY == "ALL" or p.get("category") == SELECTED_CATEGORY
        match_status = status_filter == "all" or p.get("status") == status_filter
        match_search = (
            query in p.get("name", "").lower()
            or query in p.get("criteria", "").lower()
            or query in p.get("specs", "").lower()
        )
        if match_cat and match_status and match_search:
            filtered.append(p)

    if not filtered:
        grid.innerHTML = '<div class="col-span-full bg-white p-10 rounded-2xl border border-slate-200 text-center text-slate-500 text-sm">Tidak ada produk yang cocok dengan filter pencarian.</div>'
        return

    cards = []
    for p in filtered:
        is_sold = p.get("status") == "sold"
        images = p.get("images", [])
        main_img = images[0] if images else ""
        img_count = len(images)
        wa_url = build_wa_url(p)

        badge_photo = f'<span class="absolute bottom-2.5 right-2.5 bg-black/75 text-white text-[11px] font-semibold px-2 py-0.5 rounded-md">📷 {img_count} Foto</span>' if img_count > 1 else ""
        badge_status = (
            '<span class="absolute top-3 right-3 bg-rose-600 text-white text-xs font-extrabold px-3 py-1 rounded-lg shadow">SOLD OUT</span>'
            if is_sold else
            '<span class="absolute top-3 right-3 bg-emerald-500 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow">TERSEDIA</span>'
        )
        action_btn = (
            '<button disabled class="w-full py-2.5 rounded-xl bg-slate-200 text-slate-500 font-bold text-xs cursor-not-allowed">Sudah Terjual (Sold Out)</button>'
            if is_sold else
            f'<a href="{wa_url}" target="_blank" class="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs flex items-center justify-center gap-1.5 shadow-sm transition"><span>Klik untuk Membeli</span></a>'
        )

        cards.append(f"""
        <div class="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md transition flex flex-col justify-between">
          <div>
            <div class="relative aspect-video bg-slate-100 overflow-hidden cursor-pointer" onclick="pyOpenModal({p['id']})">
              <img src="{main_img}" alt="{p['name']}" class="w-full h-full object-cover {'grayscale opacity-75' if is_sold else 'hover:scale-105 transition duration-300'}" />
              <span class="absolute top-3 left-3 bg-slate-900/80 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg">{p['category']}</span>
              {badge_photo}
              {badge_status}
            </div>
            <div class="p-4 space-y-2">
              <div class="text-[11px] font-semibold text-sky-700 bg-sky-50 inline-block px-2.5 py-0.5 rounded-md">{p['criteria']}</div>
              <h3 onclick="pyOpenModal({p['id']})" class="font-extrabold text-slate-900 text-base line-clamp-2 cursor-pointer hover:text-sky-600">{p['name']}</h3>
              <p class="text-xs text-slate-500 line-clamp-2 whitespace-pre-line">${p['specs']}</p>
            </div>
          </div>
          <div class="p-4 pt-0 space-y-3">
            <div class="pt-3 border-t border-slate-100 flex items-center justify-between">
              <div>
                <div class="text-[10px] text-slate-400 font-semibold uppercase">Harga Produk</div>
                <div class="text-lg font-extrabold {'text-slate-400 line-through' if is_sold else 'text-sky-600'}">{format_rupiah(p['price'])}</div>
              </div>
              <button onclick="pyOpenModal({p['id']})" class="text-xs font-bold text-slate-600 hover:text-sky-600 underline">
                Lihat {img_count} Foto & Spek
              </button>
            </div>
            {action_btn}
          </div>
        </div>
        """)

    grid.innerHTML = "".join(cards)


def open_product_modal(prod_id):
    products = APP_DATA.get("products", [])
    p = next((x for x in products if x["id"] == prod_id), None)
    if not p:
        return

    is_sold = p.get("status") == "sold"
    document.getElementById("modalCategoryBadge").textContent = p.get("category", "")
    document.getElementById("modalTitle").textContent = p.get("name", "")
    document.getElementById("modalCriteria").textContent = p.get("criteria", "")
    document.getElementById("modalPrice").textContent = format_rupiah(p.get("price", 0))
    document.getElementById("modalSpecs").textContent = p.get("specs", "")
    document.getElementById("modalOwnerName").textContent = APP_DATA.get("store", {}).get("owner_name", "Fadhil Herliyananda")

    overlay = document.getElementById("modalStatusOverlay")
    if is_sold:
        overlay.classList.remove("hidden")
    else:
        overlay.classList.add("hidden")

    images = p.get("images", [])
    document.getElementById("modalMainImage").src = images[0] if images else ""

    thumbs = []
    for idx, img in enumerate(images):
        border_cls = "border-sky-500" if idx == 0 else "border-slate-200"
        thumbs.append(
            f'<img src="{img}" onclick="document.getElementById(\'modalMainImage\').src=\'{img}\'" '
            f'class="w-16 h-12 object-cover rounded-lg border-2 {border_cls} cursor-pointer hover:border-sky-500 shrink-0" />'
        )
    document.getElementById("modalThumbnails").innerHTML = "".join(thumbs)

    buy_btn = document.getElementById("modalBuyBtn")
    if is_sold:
        buy_btn.removeAttribute("href")
        buy_btn.className = "w-full py-3.5 px-4 rounded-xl bg-slate-300 text-slate-600 font-extrabold text-sm flex items-center justify-center cursor-not-allowed"
        buy_btn.textContent = "Produk Sudah Terjual (Sold Out)"
    else:
        buy_btn.href = build_wa_url(p)
        buy_btn.className = "w-full py-3.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg transition"
        buy_btn.textContent = "Klik untuk Membeli via WhatsApp"

    document.getElementById("productModal").classList.remove("hidden")


def close_product_modal(*args):
    document.getElementById("productModal").classList.add("hidden")


def render_testimonials():
    grid = document.getElementById("testimonialGrid")
    testis = APP_DATA.get("testimonials", [])
    cards = []
    for t in testis:
        stars = "★" * int(t.get("rating", 5))
        cards.append(f"""
        <div class="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm flex flex-col justify-between">
          <div>
            <div class="aspect-video bg-slate-100 overflow-hidden">
              <img src="{t.get('image', '')}" alt="Bukti {t.get('buyer_name', '')}" class="w-full h-full object-cover" />
            </div>
            <div class="p-5 space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-amber-400 text-sm font-bold">{stars}</span>
                <span class="text-[11px] text-slate-400">{t.get('date', '')}</span>
              </div>
              <div class="text-xs font-bold text-sky-700 bg-sky-50 px-2.5 py-1 rounded-md inline-block">{t.get('product_name', '')}</div>
              <p class="text-sm text-slate-700 italic">"{t.get('review', '')}"</p>
            </div>
          </div>
          <div class="px-5 py-3 bg-slate-50 border-t border-slate-100 flex items-center justify-between text-xs">
            <span class="font-bold text-slate-800">Pembeli: {t.get('buyer_name', '')}</span>
            <span class="text-emerald-600 font-bold">✔ Transaksi Sukses</span>
          </div>
        </div>
        """)
    grid.innerHTML = "".join(cards)


def render_statistics():
    products = APP_DATA.get("products", [])
    total = len(products)
    sold_products = [p for p in products if p.get("status") == "sold"]
    available_count = total - len(sold_products)
    total_revenue = sum(int(p.get("price", 0)) for p in sold_products)

    document.getElementById("statsCards").innerHTML = f"""
      <div class="bg-white p-5 rounded-2xl border border-slate-200">
        <div class="text-xs text-slate-500 font-semibold">Total Produk Terdaftar</div>
        <div class="text-3xl font-extrabold text-slate-900 mt-1">{total}</div>
      </div>
      <div class="bg-white p-5 rounded-2xl border border-slate-200">
        <div class="text-xs text-slate-500 font-semibold">Stok Tersedia (Ready)</div>
        <div class="text-3xl font-extrabold text-sky-600 mt-1">{available_count}</div>
      </div>
      <div class="bg-white p-5 rounded-2xl border border-slate-200">
        <div class="text-xs text-slate-500 font-semibold">Produk Terjual (Sold Out)</div>
        <div class="text-3xl font-extrabold text-emerald-600 mt-1">{len(sold_products)}</div>
      </div>
      <div class="bg-white p-5 rounded-2xl border border-slate-200">
        <div class="text-xs text-slate-500 font-semibold">Total Omzet Terjual</div>
        <div class="text-2xl font-extrabold text-amber-600 mt-1">{format_rupiah(total_revenue)}</div>
      </div>
    """

    categories = ["Roblox", "Mobile Legends", "Free Fire", "Top-Up & Lainnya"]
    cat_html = []
    for cat in categories:
        cat_all = [p for p in products if p.get("category") == cat]
        cat_sold = [p for p in sold_products if p.get("category") == cat]
        pct = round((len(cat_sold) / len(cat_all)) * 100) if cat_all else 0
        cat_html.append(f"""
          <div class="space-y-1">
            <div class="flex justify-between text-xs font-bold">
              <span>{cat}</span>
              <span class="text-slate-500">{len(cat_sold)} Terjual dari {len(cat_all)} Produk ({pct}%)</span>
            </div>
            <div class="w-full h-3 bg-slate-100 rounded-full overflow-hidden">
              <div class="h-full bg-sky-500 rounded-full" style="width: {pct}%"></div>
            </div>
          </div>
        """)
    document.getElementById("categoryChart").innerHTML = "".join(cat_html)

    sold_list_el = document.getElementById("soldList")
    if not sold_products:
        sold_list_el.innerHTML = '<p class="text-xs text-slate-500 py-4">Belum ada produk berstatus Sold Out.</p>'
    else:
        sold_list_el.innerHTML = "".join([
            f"""
            <div class="py-3 flex items-center justify-between text-xs">
              <div>
                <div class="font-bold text-slate-800">{p['name']}</div>
                <div class="text-slate-400">{p['category']} • {format_rupiah(p['price'])}</div>
              </div>
              <span class="bg-rose-100 text-rose-700 font-bold px-2.5 py-1 rounded-md">SOLD OUT</span>
            </div>
            """ for p in sold_products
        ])


def render_portfolio():
    store = APP_DATA.get("store", {})
    port = APP_DATA.get("portfolio", {})
    document.getElementById("portOwnerName").textContent = store.get("owner_name", "Fadhil Herliyananda")
    document.getElementById("portSubtitle").textContent = f"Owner {store.get('store_name', 'Nanda Store')} • Web Developer & Digital Merchant"
    document.getElementById("portBio").textContent = port.get("bio", "")
    highlights = port.get("highlights", [])
    document.getElementById("portHighlights").innerHTML = "".join([
        f"""
        <div class="p-4 rounded-xl bg-sky-50/70 border border-sky-100">
          <h4 class="font-bold text-sky-900 text-sm">✔ {h['title']}</h4>
          <p class="text-xs text-slate-600 mt-1">{h['desc']}</p>
        </div>
        """ for h in highlights
    ])


window.pySwitchTab = create_proxy(switch_tab)
window.pySetCategory = create_proxy(set_category)
window.pyRenderCatalog = create_proxy(render_catalog)
window.pyOpenModal = create_proxy(open_product_modal)
window.pyCloseModal = create_proxy(close_product_modal)

asyncio.ensure_future(load_initial_data())
