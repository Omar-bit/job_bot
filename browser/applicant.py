from playwright.sync_api import sync_playwright
import os
import json
import time
from ai.form_agent import fill_form

def login_and_collect_jobs():
    login_and_collect_jobs_attempts = 3
    while login_and_collect_jobs_attempts > 0:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                page = browser.new_page()

                page.goto("https://jobright.ai/", timeout=60000)
                btn = page.get_by_text("SIGN IN", exact=True)
                print("btn", btn)
                btn.click()
                print("clicked")

                # time.sleep(100)
                page.fill(selector="input[id=basic_email]", value="bouassidaomar9.plus@gmail.com")
                page.fill(selector="input[type=password]", value="50302236Bo3!")
                # Try a more specific selector for the SIGN IN button
                sign_in_btn = page.query_selector('button[type="submit"].index_sign-in-button__jjge4')
                if sign_in_btn:
                    sign_in_btn.click()
                    print("Clicked SIGN IN button with specific class selector.")
                else:
                    print("Could not find SIGN IN button with specific class selector, trying generic selector.")
                    page.click("button[type=submit]")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(2000)  # Wait 2 seconds to ensure login is processed

                # page.goto("https://jobright.ai/jobs/recommend", timeout=60000)

                # Wait for job cards to load. Use a retry loop and a more specific selector (div[data-index])
                max_attempts = 6
                attempt = 0
                job_links = []
                print("assba assouba")
                while attempt < max_attempts:
                    try:
                        print(f"Waiting for job cards (attempt {attempt+1}/{max_attempts})...")
                        page.wait_for_selector("div[data-index]", timeout=5000)

                        # Updated logic to parse job cards based on the provided HTML structure
                        job_cards = page.query_selector_all("div.job-card-flag-classname, div.index_job-card__AsPKC")
                        job_details = []

                        # Updated logic to extract job application link
                        job_application_links = []

                        for card in job_cards:
                            try:
                                # Click on the job card to navigate to the job details page
                                card.click()
                                page.wait_for_load_state("networkidle")

                                # Locate the APPLY NOW button and extract the href
                                # apply_now_button = page.query_selector("button#apply-now-button-id")
                                apply_now_button = page.query_selector("button#apply-now-button-id")
                                
                                if apply_now_button:
                                    persue_btn = page.get_by_role("button", name="Apply without Customizing")
                                    print("persue_btn",persue_btn)
                                    if persue_btn:
                                        persue_btn.click()
                                        print("Clicked 'Apply without Customizing' button.")
                                    # job_application_page = popup_info.value
                                    # print ("job_application_page",job_application_page)
                                    page.wait_for_load_state("networkidle")

                                    # Extract the URL of the job application form
                                    job_application_links.append(page.url)
                                    print("zebiii" , page.url)

                                    # Close the job application tab
                                    page.close()

                                # Handle pop-up for 'Apply without Customizing'
                                try:
                                    modal = page.locator("div.ant-modal")
                                    if modal.is_visible():
                                        apply_without_customizing_button = modal.locator("button.index_cancelButton__FmM70")
                                        if apply_without_customizing_button.is_visible():
                                            apply_without_customizing_button.click()
                                            print("Clicked 'Apply without Customizing' button in the modal.")

                                            # Wait for the job application page to open in a new tab
                                            with page.expect_popup() as popup_info:
                                                apply_without_customizing_button.click()
                                            job_application_page = popup_info.value
                                            job_application_page.wait_for_load_state("networkidle")

                                            # Extract the URL of the job application form
                                            job_application_links.append(job_application_page.url)

                                            # Close the job application tab
                                            job_application_page.close()
                                except Exception as e:
                                    print("Failed to handle the modal or click 'Apply without Customizing':", e)

                                # Navigate back to the job cards page
                                page.go_back()
                                page.wait_for_load_state("networkidle")
                            except Exception as e:
                                print("Failed to extract job application link:", e)

                        print(f"Extracted {len(job_application_links)} job application links.", job_application_links)
                        return job_application_links
                    except Exception as e:
                        print("Selector wait failed or no jobs yet:", e)
                        attempt += 1
                        # Try a gentle reload in case of partial load
                        try:
                            page.reload(timeout=60000)
                        except:
                            pass

                # Fallback: try a more generic selector if none found
                if not job_links:
                    print("No job links found with job-card selector, trying generic href selector as fallback.")
                    try:
                        page.wait_for_selector("a[href^='http']", timeout=5000)
                        job_links = page.eval_on_selector_all(
                            "a[href^='http']",
                            "els => els.map(e => e.href)"
                        )
                    except Exception as e:
                        print("Fallback selector also failed:", e)

                print(f"Collected {len(job_links)} job links.", job_links)
                # Short pause to stabilize; remove long sleeps
                page.wait_for_timeout(1500)

                return list(set(job_links))[:3]
        except Exception as e:
            print("Failed to collect jobs:", e)
            login_and_collect_jobs_attempts-=1
    return []

def apply_to_job(url, profile):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(url)
        page.wait_for_timeout(3000)

        inputs = page.eval_on_selector_all(
            "input, textarea, select",
            """
            els => els.map(e => ({
                tag: e.tagName,
                name: e.name,
                placeholder: e.placeholder,
                type: e.type,
                selector: e.tagName.toLowerCase()
            }))
            """
        )

        ai_values = fill_form(inputs, profile)

        for selector, value in ai_values.items():
            try:
                page.fill(selector, value)
            except:
                pass

        print("⚠️ Form filled. Review manually before submitting.")
        page.pause()


def apply_from_recommend(job_href, profile):
    """Click Apply for a job that appears on the recommend page and handle the flows:
    - Click apply button (text could be 'Apply with Autofill' or 'APPLY NOW')
    - Handle the "Customize Your Resume" modal by choosing "Apply without Customizing"
    - Capture new popup/tab (or navigation) and run autofill on the application page
    - After completing, return to recommendations page and click "Yes, I applied!" if shown
    Returns True on success, False on failure.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://jobright.ai/jobs/recommend", timeout=60000)
        page.wait_for_load_state("networkidle")
        print(f"Looking for job card with href {job_href}")

        # Try to find an Apply button within the job card corresponding to the job_href
        apply_button_locator = page.locator(
            f"xpath=//a[@href=\"{job_href}\"]/ancestor::div[@data-index]//button[contains(translate(., 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'APPLY')]"
        ).first()

        if apply_button_locator.count() == 0:
            print("Could not find an Apply button for this job on the recommendations page. Falling back to opening the job URL directly.")
            return apply_to_job(job_href, profile)

        try:
            # Try clicking and capture a popup (new tab)
            with page.expect_popup() as popup_info:
                apply_button_locator.click()
            app_page = popup_info.value
            print("Apply clicked: application opened in new tab.")
        except Exception:
            # Maybe a modal appeared (Customize Resume). Try to click "Apply without Customizing"
            print("No popup opened. Checking for customize / confirm modal.")
            try:
                modal_apply_no = page.locator("text=Apply without Customizing")
                if modal_apply_no.count() > 0:
                    with page.expect_popup() as popup_info:
                        modal_apply_no.click()
                    app_page = popup_info.value
                    print("Clicked 'Apply without Customizing' and captured new tab.")
                else:
                    # Try clicking the apply button again and wait for navigation (external site in same tab)
                    try:
                        with page.expect_navigation(timeout=5000):
                            apply_button_locator.click()
                        app_page = page
                        print("Apply clicked and navigated in the same tab.")
                    except Exception as e:
                        print("Failed to open application page:", e)
                        return False
            except Exception as e:
                print("Failed while handling modal:", e)
                return False

        # If we have an application page, attempt autofill there
        if app_page:
            try:
                app_page.wait_for_load_state("networkidle")
            except:
                pass
            time.sleep(1)
            inputs = app_page.eval_on_selector_all(
                "input, textarea, select",
                """
                els => els.map(e => ({
                    tag: e.tagName,
                    name: e.name,
                    placeholder: e.placeholder,
                    type: e.type,
                    selector: e.tagName.toLowerCase()
                }))
                """
            )
            ai_values = fill_form(inputs, profile)
            for selector, value in ai_values.items():
                try:
                    app_page.fill(selector, value)
                except:
                    pass
            print("⚠️ Autofill on application page complete.")
            # Close popup if it was a separate page
            if app_page != page:
                try:
                    app_page.close()
                except:
                    pass

        # Focus back to recommendations page and handle "Did you apply?" popup
        try:
            page.bring_to_front()
            yes_btn = page.locator("text=Yes, I applied!")
            if yes_btn.count() > 0:
                yes_btn.click()
                print("Clicked 'Yes, I applied!' on confirmation popup.")
            else:
                page.wait_for_timeout(3000)
                if page.locator("text=Yes, I applied!").count() > 0:
                    page.locator("text=Yes, I applied!").click()
                    print("Clicked 'Yes, I applied!' after waiting.")
        except Exception as e:
            print("No confirmation popup detected or failed to close it:", e)

        return True

def login_and_collect_jobs():
    login_and_collect_jobs_attempts = 3
    while login_and_collect_jobs_attempts > 0:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                page = browser.new_page()

                page.goto("https://jobright.ai/", timeout=60000)
                btn = page.get_by_text("SIGN IN", exact=True)
                print("btn", btn)
                btn.click()
                print("clicked")

                # time.sleep(100)
                page.fill(selector="input[id=basic_email]", value="bouassidaomar9.plus@gmail.com")
                page.fill(selector="input[type=password]", value="50302236Bo3!")
                # Try a more specific selector for the SIGN IN button
                sign_in_btn = page.query_selector('button[type="submit"].index_sign-in-button__jjge4')
                if sign_in_btn:
                    sign_in_btn.click()
                    print("Clicked SIGN IN button with specific class selector.")
                else:
                    print("Could not find SIGN IN button with specific class selector, trying generic selector.")
                    page.click("button[type=submit]")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(2000)  # Wait 2 seconds to ensure login is processed

                page.goto("https://jobright.ai/jobs/recommend", timeout=60000)

                # Wait for job cards to load. Use a retry loop and a more specific selector (div[data-index])
                max_attempts = 6
                attempt = 0
                job_links = []
                while attempt < max_attempts:
                    try:
                        print(f"Waiting for job cards (attempt {attempt+1}/{max_attempts})...")
                        page.wait_for_selector("div[data-index]", timeout=5000)

                        # Updated logic to parse job cards based on the provided HTML structure
                        job_cards = page.query_selector_all("div.job-card-flag-classname, div.index_job-card__AsPKC")
                        job_details = []

                        # Updated logic to extract job application link
                        job_application_links = []

                        for card in job_cards:
                            try:
                                # Click on the job card to navigate to the job details page
                                card.click()
                                page.wait_for_load_state("networkidle")

                                # Locate the APPLY NOW button and extract the href
                                apply_now_button = page.query_selector("button#apply-now-button-id")
                                if apply_now_button:
                                    with page.expect_popup() as popup_info:
                                        apply_now_button.click()
                                    job_application_page = popup_info.value
                                    job_application_page.wait_for_load_state("networkidle")

                                    # Extract the URL of the job application form
                                    job_application_links.append(job_application_page.url)
                                    print("zebiii" , job_application_page.url)

                                    # Close the job application tab
                                    job_application_page.close()

                                # Handle pop-up for 'Apply without Customizing'
                                try:
                                    modal = page.locator("div.ant-modal")
                                    if modal.is_visible():
                                        apply_without_customizing_button = modal.locator("button.index_cancelButton__FmM70")
                                        if apply_without_customizing_button.is_visible():
                                            apply_without_customizing_button.click()
                                            print("Clicked 'Apply without Customizing' button in the modal.")

                                            # Wait for the job application page to open in a new tab
                                            with page.expect_popup() as popup_info:
                                                apply_without_customizing_button.click()
                                            job_application_page = popup_info.value
                                            job_application_page.wait_for_load_state("networkidle")

                                            # Extract the URL of the job application form
                                            job_application_links.append(job_application_page.url)

                                            # Close the job application tab
                                            job_application_page.close()
                                except Exception as e:
                                    print("Failed to handle the pop-up or click 'Apply without Customizing':", e)

                                # Navigate back to the job cards page
                                page.go_back()
                                page.wait_for_load_state("networkidle")
                            except Exception as e:
                                print("Failed to extract job application link:", e)

                        print(f"Extracted {len(job_application_links)} job application links.", job_application_links)
                        return job_application_links
                    except Exception as e:
                        print("Selector wait failed or no jobs yet:", e)
                        attempt += 1
                        # Try a gentle reload in case of partial load
                        try:
                            page.reload(timeout=60000)
                        except:
                            pass

                # Fallback: try a more generic selector if none found
                if not job_links:
                    print("No job links found with job-card selector, trying generic href selector as fallback.")
                    try:
                        page.wait_for_selector("a[href^='http']", timeout=5000)
                        job_links = page.eval_on_selector_all(
                            "a[href^='http']",
                            "els => els.map(e => e.href)"
                        )
                    except Exception as e:
                        print("Fallback selector also failed:", e)

                print(f"Collected {len(job_links)} job links.", job_links)
                # Short pause to stabilize; remove long sleeps
                page.wait_for_timeout(1500)

                return list(set(job_links))[:3]
        except Exception as e:
            print("Failed to collect jobs:", e)
            login_and_collect_jobs_attempts-=1
    return []

def apply_to_job(url, profile):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(url)
        page.wait_for_timeout(3000)

        inputs = page.eval_on_selector_all(
            "input, textarea, select",
            """
            els => els.map(e => ({
                tag: e.tagName,
                name: e.name,
                placeholder: e.placeholder,
                type: e.type,
                selector: e.tagName.toLowerCase()
            }))
            """
        )

        ai_values = fill_form(inputs, profile)

        for selector, value in ai_values.items():
            try:
                page.fill(selector, value)
            except:
                pass

        print("⚠️ Form filled. Review manually before submitting.")
        page.pause()


def apply_from_recommend(job_href, profile):
    """Click Apply for a job that appears on the recommend page and handle the flows:
    - Click apply button (text could be 'Apply with Autofill' or 'APPLY NOW')
    - Handle the "Customize Your Resume" modal by choosing "Apply without Customizing"
    - Capture new popup/tab (or navigation) and run autofill on the application page
    - After completing, return to recommendations page and click "Yes, I applied!" if shown
    Returns True on success, False on failure.
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://jobright.ai/jobs/recommend", timeout=60000)
        page.wait_for_load_state("networkidle")
        print(f"Looking for job card with href {job_href}")

        # Try to find an Apply button within the job card corresponding to the job_href
        apply_button_locator = page.locator(
            f"xpath=//a[@href=\"{job_href}\"]/ancestor::div[@data-index]//button[contains(translate(., 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'APPLY')]"
        ).first()

        if apply_button_locator.count() == 0:
            print("Could not find an Apply button for this job on the recommendations page. Falling back to opening the job URL directly.")
            return apply_to_job(job_href, profile)

        try:
            # Try clicking and capture a popup (new tab)
            with page.expect_popup() as popup_info:
                apply_button_locator.click()
            app_page = popup_info.value
            print("Apply clicked: application opened in new tab.")
        except Exception:
            # Maybe a modal appeared (Customize Resume). Try to click "Apply without Customizing"
            print("No popup opened. Checking for customize / confirm modal.")
            try:
                modal_apply_no = page.locator("text=Apply without Customizing")
                if modal_apply_no.count() > 0:
                    with page.expect_popup() as popup_info:
                        modal_apply_no.click()
                    app_page = popup_info.value
                    print("Clicked 'Apply without Customizing' and captured new tab.")
                else:
                    # Try clicking the apply button again and wait for navigation (external site in same tab)
                    try:
                        with page.expect_navigation(timeout=5000):
                            apply_button_locator.click()
                        app_page = page
                        print("Apply clicked and navigated in the same tab.")
                    except Exception as e:
                        print("Failed to open application page:", e)
                        return False
            except Exception as e:
                print("Failed while handling modal:", e)
                return False

        # If we have an application page, attempt autofill there
        if app_page:
            try:
                app_page.wait_for_load_state("networkidle")
            except:
                pass
            time.sleep(1)
            inputs = app_page.eval_on_selector_all(
                "input, textarea, select",
                """
                els => els.map(e => ({
                    tag: e.tagName,
                    name: e.name,
                    placeholder: e.placeholder,
                    type: e.type,
                    selector: e.tagName.toLowerCase()
                }))
                """
            )
            ai_values = fill_form(inputs, profile)
            for selector, value in ai_values.items():
                try:
                    app_page.fill(selector, value)
                except:
                    pass
            print("⚠️ Autofill on application page complete.")
            # Close popup if it was a separate page
            if app_page != page:
                try:
                    app_page.close()
                except:
                    pass

        # Focus back to recommendations page and handle "Did you apply?" popup
        try:
            page.bring_to_front()
            yes_btn = page.locator("text=Yes, I applied!")
            if yes_btn.count() > 0:
                yes_btn.click()
                print("Clicked 'Yes, I applied!' on confirmation popup.")
            else:
                page.wait_for_timeout(3000)
                if page.locator("text=Yes, I applied!").count() > 0:
                    page.locator("text=Yes, I applied!").click()
                    print("Clicked 'Yes, I applied!' after waiting.")
        except Exception as e:
            print("No confirmation popup detected or failed to close it:", e)

        return True