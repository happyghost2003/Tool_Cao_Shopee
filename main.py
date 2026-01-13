import time
import pandas as pd
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- CẤU HÌNH ---
def get_restaurant_name_from_url(url):
    """Trích xuất tên nhà hàng từ URL để đặt tên file"""
    try:
        # URL format: https://shopeefood.vn/ho-chi-minh/ten-nha-hang
        parts = url.rstrip('/').split('/')
        name = parts[-1] if len(parts) > 0 else "restaurant"
        # Chuyển kebab-case thành readable
        return name.replace('-', '_').title()
    except:
        return "Restaurant"

def validate_url(url):
    """Kiểm tra URL có phải ShopeeFood không"""
    url = url.strip()
    if not url.startswith('http'):
        url = 'https://' + url
    if 'shopeefood.vn' not in url:
        return None, "❌ URL không hợp lệ! Chỉ hỗ trợ ShopeeFood (shopeefood.vn)"
    return url, None

def crawl_shopeefood_full(target_url):
    print("🚀 Đang khởi động Bot... Chờ xíu nhé...")
    
    # Cấu hình Chrome để ổn định hơn
    options = uc.ChromeOptions()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--start-maximized')
    
    # Khởi tạo driver với version_main để tránh mismatch
    try:
        driver = uc.Chrome(options=options, use_subprocess=True)
    except Exception as e:
        print(f"⚠️ Lỗi khởi tạo Chrome: {e}")
        print("💡 Thử cài đặt lại: pip install --upgrade undetected-chromedriver")
        return [], []
    
    # Dict để lưu món (tránh trùng lặp)
    menu_dict = {}
    vouchers = []

    try:
        # 1. Mở trang web
        driver.get(target_url)
        print(f"✅ Đã vào trang: {target_url}")
        time.sleep(7)

        # 2. Lấy Voucher
        print("🎫 Đang quét các mã khuyến mãi...")
        soup_voucher = BeautifulSoup(driver.page_source, 'html.parser')
        promo_items = soup_voucher.find_all('div', class_='promotion-item')
        for promo in promo_items:
            try:
                content = promo.find('div', class_='content')
                if content:
                    vouchers.append(content.text.strip())
            except:
                continue
        print(f"   => Tìm thấy {len(vouchers)} mã giảm giá.")

        # 3. Thu thập menu bằng cách cuộn và lấy dữ liệu NGAY LẬP TỨC
        # Vì ShopeeFood dùng virtual scrolling (chỉ render item trong viewport)
        print("🔄 Đang cuộn và thu thập món ăn (trang sử dụng virtual scroll)...")
        
        scroll_step = 400  # Cuộn từng bước nhỏ
        max_scrolls = 100
        no_new_item_count = 0
        
        for i in range(max_scrolls):
            # Lấy dữ liệu từ các item hiện đang hiển thị
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            items = soup.find_all('div', class_='item-restaurant-row')
            
            new_items_found = 0
            for item in items:
                try:
                    name_tag = item.find('h2', class_='item-restaurant-name')
                    if not name_tag:
                        name_tag = item.find(class_='item-restaurant-name')
                    name = name_tag.text.strip() if name_tag else None
                    
                    if not name or name in menu_dict:
                        continue
                    
                    price_tag = item.find('div', class_='current-price')
                    if not price_tag:
                        price_tag = item.find(class_='current-price')
                    price_text = price_tag.text.strip() if price_tag else "0"
                    price = int(''.join(filter(str.isdigit, price_text))) if price_text else 0
                    
                    sold_tag = item.find(class_='item-restaurant-total-sold')
                    sold_text = sold_tag.text.strip() if sold_tag else "N/A"
                    
                    desc_tag = item.find('div', class_='item-restaurant-desc')
                    desc = desc_tag.text.strip() if desc_tag else ""
                    
                    menu_dict[name] = {
                        "Ten_Mon": name,
                        "Gia_Ban": price,
                        "Gia_Hien_Thi": price_text,
                        "Da_Ban": sold_text,
                        "Mo_Ta": desc
                    }
                    new_items_found += 1
                except Exception as e:
                    continue
            
            if new_items_found > 0:
                print(f"   Cuộn {i+1}: Thêm {new_items_found} món mới. Tổng: {len(menu_dict)} món")
                no_new_item_count = 0
            else:
                no_new_item_count += 1
            
            # Nếu đã cuộn nhiều mà không có món mới -> dừng
            if no_new_item_count >= 15:
                print("   => Đã load hết menu!")
                break
            
            # Cuộn xuống từng bước nhỏ
            driver.execute_script(f"window.scrollBy(0, {scroll_step});")
            time.sleep(0.5)
        
        print(f"\n🍲 Tổng cộng thu thập được: {len(menu_dict)} món")
        return vouchers, list(menu_dict.values())

    finally:
        driver.quit()
        print("🛑 Đã đóng trình duyệt!")

# --- CHẠY TOOL ---
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🍜 TOOL CÀO DỮ LIỆU SHOPEEFOOD 🍜")
    print("="*60)
    print("📌 Hướng dẫn: Paste link nhà hàng từ ShopeeFood vào đây")
    print("📌 Ví dụ: https://shopeefood.vn/ho-chi-minh/phuc-long-le-van-luong")
    print("="*60 + "\n")
    
    # Nhập URL từ người dùng
    while True:
        url_input = input("🔗 Nhập link ShopeeFood: ").strip()
        
        if not url_input:
            print("⚠️  Bạn chưa nhập link! Thử lại nhé.\n")
            continue
            
        target_url, error = validate_url(url_input)
        
        if error:
            print(f"{error}\n")
            continue
        
        break
    
    # Lấy tên nhà hàng từ URL để đặt tên file
    restaurant_name = get_restaurant_name_from_url(target_url)
    print(f"\n📍 Nhà hàng: {restaurant_name}")
    print("-"*60)
    
    # Chạy scraper
    list_voucher, list_menu = crawl_shopeefood_full(target_url)
    
    print("\n" + "="*50)
    print("📢 DANH SÁCH VOUCHER:")
    print("="*50)
    if list_voucher:
        for i, v in enumerate(list_voucher, 1):
            print(f" {i}. {v}")
    else:
        print(" Không tìm thấy voucher nào.")
    
    print("\n" + "="*50)
    print(f"📊 MENU - Tìm thấy tổng cộng: {len(list_menu)} món")
    print("="*50)
    for i, item in enumerate(list_menu[:15], 1):
        print(f" {i}. {item['Ten_Mon']} - {item['Gia_Hien_Thi']}")
    if len(list_menu) > 15:
        print(f" ... và {len(list_menu) - 15} món khác")
    
    # Lưu file với tên nhà hàng
    if list_menu:
        menu_filename = f'Menu_{restaurant_name}.csv'
        df = pd.DataFrame(list_menu)
        df.to_csv(menu_filename, index=False, encoding='utf-8-sig')
        print(f"\n💾 Đã lưu file menu: {menu_filename}")
    else:
        print("\n⚠️ Không tìm thấy món ăn nào!")
    
    if list_voucher:
        voucher_filename = f'Vouchers_{restaurant_name}.csv'
        df_voucher = pd.DataFrame({"Voucher": list_voucher})
        df_voucher.to_csv(voucher_filename, index=False, encoding='utf-8-sig')
        print(f"💾 Đã lưu file voucher: {voucher_filename}")
    
    print("\n" + "="*60)
    print("✅ HOÀN THÀNH! Cảm ơn bạn đã sử dụng tool.")
    print("="*60 + "\n")

