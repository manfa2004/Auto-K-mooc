import os
import time
import glob
import re
import urllib.parse
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoAlertPresentException
from selenium.webdriver.chrome.options import Options

# ==========================================
# 1. 파일 다운로드 및 폼 양식 정보 세팅
# ==========================================
download_dir = os.path.abspath("C:/Users/user/Desktop/code/test/downloads") 

if not os.path.exists(download_dir):
    os.makedirs(download_dir)

# 사용자 정보 정의
room_number = "307" 
user_name = "유시형"
print_month = datetime.now().month
print_date = datetime.now().strftime("%Y-%m-%d")

# 파일 저장 규격 정의 (호실_이름_월.pdf)
final_file_name = f"{room_number}_{user_name}_{print_month}월.pdf"

# 생성된 구글 폼 URL 목록을 저장할 리스트
form_urls = []

# 셀레니움 크롬 브라우저 자체 보안 차단 완화 옵션
options = Options()
options.add_argument("--mute-audio")
options.add_argument("--disable-web-security")
options.add_argument("--allow-running-insecure-content")
options.add_argument("--disable-features=InsecureDownloadWarnings")

prefs = {
    "download.default_directory": download_dir,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True,
    "profile.default_content_setting_values.automatic_downloads": 1,
    "safebrowsing.enabled": True, 
    "safebrowsing.disable_download_protection": True
}
options.add_experimental_option("prefs", prefs)

driver = webdriver.Chrome(options=options)
driver.maximize_window()

# ==========================================
# 2. 로그인 및 마이페이지 이동
# ==========================================
driver.get("https://www.kmooc.kr/login")
print("로그인 페이지로 이동했습니다.")
time.sleep(5)

driver.find_element(By.XPATH, "//*[@id='userid']").send_keys("sihyeongyu9@gmail.com")
driver.find_element(By.XPATH, "//*[@id='password']").send_keys("ryan2004^^")
driver.find_element(By.XPATH, "//*[@id='main']/div[2]/div/div/form/div/div[4]/button[1]").click()

time.sleep(5)
try:
    driver.switch_to.alert.accept()
except NoAlertPresentException:
    pass
print("로그인 완료했습니다.")

time.sleep(5)
mypage_button = driver.find_element(By.XPATH, "/html/body/div[3]/header/div[1]/div/div/div[2]/div[1]/a")
mypage_button.click()
print("나의 강의실로 이동했습니다.")
time.sleep(8)

# ==========================================
# 3. 상위 4개 강좌 추출 및 순회
# ==========================================
course_cards = driver.find_elements(By.CSS_SELECTOR, "div.card-course")
top_4_courses = course_cards[:4] 

print(f"\n상위 {len(top_4_courses)}개 강좌의 이수증 다운로드 및 링크 조회를 시작합니다.")

for card in top_4_courses:
    course_name_raw = card.get_attribute("data-fullname")
    if not course_name_raw:
        continue
        
    safe_course_name = re.sub(r'[\\/*?:"<>|]', "", course_name_raw).strip()
    print(f"\n[대상 강좌] {safe_course_name}")

    # 강좌명으로 독립 폴더 생성
    course_folder = os.path.join(download_dir, safe_course_name)
    if not os.path.exists(course_folder):
        os.makedirs(course_folder)

    cert_buttons = card.find_elements(By.CSS_SELECTOR, "a.btn-cert-popup")
    
    if len(cert_buttons) == 0:
        print(" -> (스킵) 아직 이수증이 발급되지 않은 강좌입니다.")
        continue

    # ==========================================
    # 4. 이수증 다운로드 및 파일 분류 로직
    # ==========================================
    print(" -> 이수증 팝업 창을 엽니다.")
    driver.execute_script("arguments[0].click();", cert_buttons[0])
    time.sleep(5) 

    driver.switch_to.window(driver.window_handles[-1])

    try:
        download_btn = driver.find_element(By.XPATH, "//button[contains(text(), '이수증 다운로드')]")
        driver.execute_script("arguments[0].click();", download_btn)
        print(" -> 다운로드 진행 중...")

        time.sleep(5) 
        
        timeout = 60 
        while timeout > 0:
            if not glob.glob(os.path.join(download_dir, "*.crdownload")):
                break
            time.sleep(1)
            timeout -= 1

        if timeout == 0:
            print(" -> (오류) 다운로드 시간이 초과되었습니다.")
        else:
            time.sleep(3) 
            
            list_of_files = [f for f in glob.glob(os.path.join(download_dir, '*')) if os.path.isfile(f)]
            
            if list_of_files:
                latest_file = max(list_of_files, key=os.path.getctime)
                new_file_path = os.path.join(course_folder, final_file_name)
                
                try:
                    os.rename(latest_file, new_file_path)
                    print(f" -> (성공) 분류 완료: {final_file_name}")
                except FileExistsError:
                    os.remove(new_file_path) 
                    os.rename(latest_file, new_file_path)
                    print(f" -> (성공) 덮어쓰기 완료: {final_file_name}")

                # ==========================================
                # 5. 제출 폼 프리필 링크 동적 생성
                # ==========================================
                encoded_course_name = urllib.parse.quote(safe_course_name)
                encoded_user_name = urllib.parse.quote(user_name)
                
                google_form_url = (
                    f"https://docs.google.com/forms/d/e/1FAIpQLSeY5joCtHXI9M_lx1hr4Xx0jYCIABP2wJtlqKApJ4xFPE5Rkg/viewform"
                    f"?entry.1966333244={room_number}"
                    f"&entry.1633341697={encoded_user_name}"
                    f"&entry.1427207650={encoded_course_name}"
                    f"&entry.53863519={print_date}"
                )
                form_urls.append(google_form_url)

    except Exception as e:
        print(f" -> (오류) 팝업 처리 중 문제 발생: {e}")

    if len(driver.window_handles) > 1:
        driver.close()
        driver.switch_to.window(driver.window_handles[0])
    
    time.sleep(5) 

driver.quit()

# ==========================================
# 6. 최종 구글 폼 제출 링크 4줄 출력
# ==========================================
print("\n" + "="*80)
print("[출력 결과] 아래 생성된 링크를 클릭하면 데이터가 채워진 상태로 이동합니다.")
print("="*80)
for url in form_urls:
    print(url)
    print("\n\n")
