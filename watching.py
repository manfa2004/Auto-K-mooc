import re # 정규표현식 모듈 추가
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
import time
from selenium.common.exceptions import UnexpectedAlertPresentException, NoAlertPresentException
from selenium.webdriver.chrome.options import Options

options = Options()
options.add_argument("--mute-audio")

driver = webdriver.Chrome(options=options)

driver.maximize_window()

# 로그인 페이지로 이동
driver.get("https://www.kmooc.kr/login")
print("로그인 페이지로 이동했습니다.")

login_id = driver.find_element(By.XPATH, "//*[@id='userid']")
login_password = driver.find_element(By.XPATH, "//*[@id='password']")

login_id.send_keys("sihyeongyu9@gmail.com")
login_password.send_keys("ryan2004^^")

login_button = driver.find_element(By.XPATH, "//*[@id='main']/div[2]/div/div/form/div/div[4]/button[1]")
login_button.click()
print("로그인 완료했습니다.")

time.sleep(5)

try:
    alert = driver.switch_to.alert
    alert.accept()
except NoAlertPresentException:
    pass

time.sleep(5)

mypage_button = driver.find_element(By.XPATH, "/html/body/div[3]/header/div[1]/div/div/div[2]/div[1]/a")
mypage_button.click()

print("나의 강의실로 이동했습니다.")


time.sleep(5)

main_classroom_url = driver.current_url

uncompleted_course_ids = []
course_cards = driver.find_elements(By.CSS_SELECTOR, "div.card-course")

print("미수강 강좌 확인중...")

for card in course_cards:
    card_text = card.text
    course_id = card.get_attribute("data-courseid")
    course_name = card.get_attribute("data-fullname")
    
    certificate_buttons = card.find_elements(By.CSS_SELECTOR, "a.btn-cert-popup")
    
    if len(certificate_buttons) == 0:
        required_match = re.search(r"학습활동완료 개수\s*:\s*(\d+)", card_text)
        completed_match = re.search(r"(\d+)개\s*완료", card_text)
        
        if required_match and completed_match:
            required_count = int(required_match.group(1))
            completed_count = int(completed_match.group(1))
            
            if completed_count >= required_count:
                continue
                
        if course_id:
            uncompleted_course_ids.append(course_id)

print(f"미수강 강좌 수: {len(uncompleted_course_ids)}")

for course_id in uncompleted_course_ids:
    print(f"강좌 ID {course_id}의 미수강 활동을 진행 중입니다...")
    target_url = f"https://lms.kmooc.kr/course/view.php?id={course_id}"
    
    driver.get(target_url)

    time.sleep(5)

    activity_list = driver.find_elements(By.CSS_SELECTOR, "li.activity.vod.modtype_vod")

    for activity in activity_list:
        # 요소가 사라지거나 로딩되지 않았을 때를 대비한 1차 방어막
        try:
            completion_status = activity.find_element(By.CSS_SELECTOR, "span.autocompletion img").get_attribute("title")
        except Exception as e:
            print(f"영상 상태 확인 중 오류 발생, 다음으로 넘어갑니다.")
            continue

        if '완료함' in completion_status:
            continue

        if '완료하지 못함' in completion_status:
            print(f"활동 '{activity.text}'를 진행 중입니다...")
            
            # VOD 팝업 실행 및 대기 로직을 통째로 묶는 2차 방어막
            try:
                activity.find_element(By.CSS_SELECTOR, "a").click()
                
                time.sleep(2) # 팝업이 뜰 때까지 약간의 여유 대기 추가
                driver.switch_to.window(driver.window_handles[-1])

                popup_body = driver.find_element(By.TAG_NAME, 'body')
                ActionChains(driver).move_to_element(popup_body).click().perform()

                try:
                    alert = driver.switch_to.alert
                    alert.accept()
                except NoAlertPresentException:
                    pass

                time.sleep(1)

                duration_element = driver.find_element(By.CSS_SELECTOR, "span.vjs-duration-display")
                duration_text = duration_element.text.strip()

                minutes, seconds = map(int, duration_text.split(':'))
                total_seconds = minutes * 60 + seconds + 10

                print(f"총 {total_seconds}초 대기합니다.")
                time.sleep(total_seconds)

                # 정상적으로 다 본 경우 팝업 닫기
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

            except Exception as e:
                # 중간에 크롬이 튕기거나 인터넷이 끊겨서 에러가 난 경우
                print(f"영상 재생 중 오류 발생 (건너뜁니다): {e}")
                
                # [핵심] 에러 때문에 팝업이 닫히지 않고 남아있다면 메인 루프가 망가집니다.
                # 현재 열린 창이 2개 이상(메인창 + 에러난 팝업)이라면 팝업을 강제로 닫고 복귀합니다.
                if len(driver.window_handles) > 1:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])
                continue # 다음 VOD 영상으로 안전하게 넘어감

    survey_url = f"https://lms.kmooc.kr/local/ubassessment/respond.php?id=1&courseid={course_id}"
    driver.get(survey_url)

    time.sleep(5)

    # 객관식 문항(li 태그)을 먼저 찾아봅니다.
    choice_questions = driver.find_elements(By.CSS_SELECTOR, "li.itemtype-choice")

    # [보완점] 만약 찾은 문항의 개수가 0개라면? = 이미 설문을 했거나 닫힌 상태
    if len(choice_questions) == 0:
        print(f"이미 설문이 완료되었거나 진행할 수 없는 상태입니다. (course_id: {course_id}) 스킵합니다.")
        continue # 다음 강좌(for문의 처음)로 바로 넘어감
    
    # 문항이 존재한다면 정상적으로 설문 자동 체크 진행
    print(f"설문조사를 진행합니다. (course_id: {course_id})")
    for i, question in enumerate(choice_questions):
        radio_buttons = question.find_elements(By.CSS_SELECTOR, "input[type='radio']")
    
        if radio_buttons:
            if i == 0:
                driver.execute_script("arguments[0].click();", radio_buttons[2])
            else:
                driver.execute_script("arguments[0].click();", radio_buttons[-1])

    time.sleep(5)

    try:
        # 저장 버튼 찾기 및 클릭
        save_button = driver.find_element(By.XPATH, "//button[contains(text(), '저장')] | //input[@value='저장']")
        driver.execute_script("arguments[0].click();", save_button)
        print(f"설문조사 저장 완료 (course_id: {course_id})")
    except Exception as e:
        print(f"저장 버튼 클릭 실패 (course_id: {course_id}): {e}")

    time.sleep(5) # 저장 후 서버 반영을 위한 약간의 대기

# 모든 미이수 강좌 순회 완료 후 브라우저 종료
driver.quit()