
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
import os


class Nutrients:
    def __init__(self, gFat=0, gCarb=0, gProtein=0):
        self.gFat = gFat
        self.gCarb = gCarb
        self.gProtein = gProtein


class Meal:
    def __init__(self, meal_type="", description="", nutrients=None):
        self.meal_type = meal_type
        self.description = description
        self.nutrients = nutrients if nutrients is not None else Nutrients()


def get_menu(link, mail, pwd):
    if not link or not mail or not pwd:
        raise ValueError("Website link, email or password is missing in .env")

    driver = webdriver.Chrome()

    try:
        driver.set_window_size(1500, 800)
        driver.get(link)

        wait = WebDriverWait(driver, 15)

        sign_in_button = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//a[@class='button btn-1'][@data-popup-open='login-register']")
            )
        )
        sign_in_button.click()

        wait.until(
            EC.visibility_of_element_located((By.ID, "popup-login-register"))
        )

        username_field = driver.find_element(By.NAME, "_username")
        username_field.send_keys(mail)

        password_field = driver.find_element(By.NAME, "_password")
        password_field.send_keys(pwd)

        submit_button = driver.find_element(
            By.CSS_SELECTOR, 'input[type="submit"][value="Log in"]'
        )
        submit_button.click()

        wait.until(
            EC.visibility_of_element_located((By.ID, "account-nav"))
        )

        print("Logged in successfully!")

        menu_link = wait.until(
            EC.element_to_be_clickable((By.ID, "menu-link"))
        )
        menu_link.click()

        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, '//*[contains(text(), "Your menu")]')
            )
        )

        return driver.page_source

    finally:
        driver.quit()


def get_meals(html_content):
    soup = BeautifulSoup(html_content, "html.parser")
    meals_list = []

    today = soup.find(
        "div",
        {"data-date": str(datetime.today().date())}
    )

    if today is None:
        print("No menu found for today.")
        return meals_list

    meals = today.find_all("div", {"class": "meal"})

    for meal in meals:
        meal_nutrients = Nutrients()

        nutrients = meal.find_all("div", {"class": "nutrient"})

        for nutrient in nutrients:
            nutrient_divs = nutrient.find_all("div")

            if len(nutrient_divs) < 2:
                continue

            nutrient_name = nutrient_divs[0].get_text(strip=True).lower()
            nutrient_value = nutrient_divs[1].get_text(strip=True)

            try:
                nutrient_value = float(
                    nutrient_value.replace("g", "").replace(",", ".").strip()
                )
            except ValueError:
                print(f"Invalid nutrient value: {nutrient_value}")
                continue

            if nutrient_name == "fat":
                meal_nutrients.gFat = nutrient_value

            elif nutrient_name == "carbohydrate":
                meal_nutrients.gCarb = nutrient_value

            elif nutrient_name == "protein":
                meal_nutrients.gProtein = nutrient_value

        meal_type_element = meal.find("div", {"class": "type"})
        description_element = meal.find("div", {"class": "description"})

        if meal_type_element is None or description_element is None:
            continue

        meal_type = meal_type_element.get_text(strip=True)
        description = description_element.get_text(strip=True)

        meals_list.append(
            Meal(
                str(meal_type),
                description.replace("*", ""),
                meal_nutrients
            )
        )

    return meals_list


def get_totals(meals):
    total_fats = 0
    total_carbs = 0
    total_proteins = 0

    for meal in meals:
        total_fats += meal.nutrients.gFat
        total_carbs += meal.nutrients.gCarb
        total_proteins += meal.nutrients.gProtein

    return {
        "totalFats": round(total_fats, 2),
        "totalCarbs": round(total_carbs, 2),
        "totalProteins": round(total_proteins, 2),
    }


def prepare_content(meals, totals):
    content = ""

    for meal in meals:
        content += f"""
{meal.meal_type}
--------------------
Description: {meal.description}
Fats: {meal.nutrients.gFat} grams
Carbohydrates: {meal.nutrients.gCarb} grams
Proteins: {meal.nutrients.gProtein} grams
-------------------------------------------------
"""

    return f"""Daily Nutrition Report
Date: {datetime.today().date()}

Total Fats: {totals['totalFats']} grams
Total Carbohydrates: {totals['totalCarbs']} grams
Total Proteins: {totals['totalProteins']} grams
-------------------------------------------------
{content}
"""


def send_mail(mail, pwd, content):
    msg = MIMEText(content, "plain", "utf-8")

    msg["Subject"] = f"Daily Nutrients Report - {datetime.today().date()}"
    msg["From"] = mail
    msg["To"] = mail

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp_server:
        smtp_server.login(mail, pwd)
        smtp_server.sendmail(mail, [mail], msg.as_string())

    print("Message sent successfully!")


def main():
    load_dotenv()

    website_link = os.getenv("WEBSITE_LINK")
    email = os.getenv("E_MAIL")
    website_password = os.getenv("WEBSITE_PASSWORD")
    application_password = os.getenv("APPLICATION_PASSWORD")

    if not all([website_link, email, website_password, application_password]):
        raise ValueError("One or more environment variables are missing.")

    try:
        source = get_menu(
            website_link,
            email,
            website_password
        )

        meals = get_meals(source)

        if not meals:
            print("No meals found. Email was not sent.")
            return

        totals = get_totals(meals)
        content = prepare_content(meals, totals)

        send_mail(email, application_password, content)

    except Exception as error:
        print(f"An error occurred: {error}")


if __name__ == "__main__":
    main()
