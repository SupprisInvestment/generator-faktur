import streamlit as st
from fpdf import FPDF
import os
import qrcode
from datetime import date
import pandas as pd
import unicodedata
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from email.mime.text import MIMEText

# --- NASTAVENÍ E-MAILU ---
ODESILACI_GMAIL = "suppris.investment@gmail.com"
CILOVY_EMAIL = "faktury@suppris.cz"

# --- KONTROLA HESLA ---
def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if not st.session_state["password_correct"]:
        st.title("🔒 Přihlášení do aplikace")
        pwd = st.text_input("Zadejte přístupové heslo", type="password")
        if st.button("Vstoupit"):
            # Heslo se bere z bezpečného trezoru Streamlitu
            if pwd == st.secrets["APP_PASSWORD"]:
                st.session_state["password_correct"] = True
                st.rerun()
            else:
                st.error("❌ Špatné heslo!")
        return False
    return True

# --- SPUŠTĚNÍ APLIKACE ---
if check_password():
    
    def cisty_text(text):
        if not isinstance(text, str): text = str(text)
        return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')

    def format_cena(castka):
        return f"{castka:,.2f}".replace(",", " ").replace(".", ",")

    def odeslat_emailem(soubor_nazev, cislo_faktury, odberatel):
        try:
            msg = MIMEMultipart()
            msg['From'] = ODESILACI_GMAIL
            msg['To'] = CILOVY_EMAIL
            msg['Subject'] = f"Faktura č. {cislo_faktury} - {odberatel}"
            body = f"Nová faktura vygenerovaná v aplikaci.\nČíslo: {cislo_faktury}\nOdběratel: {odberatel}\nDatum: {date.today().strftime('%d.%m.%Y')}"
            msg.attach(MIMEText(cisty_text(body), 'plain'))
            
            with open(soubor_nazev, "rb") as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f"attachment; filename= {soubor_nazev}")
                msg.attach(part)
                
            server = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
            server.starttls()
            # Heslo aplikace k emailu se bere z bezpečného trezoru Streamlitu
            server.login(ODESILACI_GMAIL, st.secrets["EMAIL_PASSWORD"])
            server.sendmail(ODESILACI_GMAIL, CILOVY_EMAIL, msg.as_string())
            server.quit()
            return True
        except Exception as e:
            st.error(f"Chyba při odesílání e-mailu: {e}")
            return False

    # --- UI APLIKACE ---
    st.title("📄 Generátor faktur")
    st.write(f"Zálohy se automaticky odesílají na e-mail: **{CILOVY_EMAIL}**")

    st.header("1. Informace o dodavateli")
    col1, col2 = st.columns(2)
    with col1:
        dodavatel_nazev = st.text_input("Název dodavatele", value="MillionG s.r.o.")
        dodavatel_adresa = st.text_area("Sídlo dodavatele", value="Záhřebská 562/41\n120 00 Praha")
        dodavatel_rejstrik = st.text_input("Zápis v rejstříku", value="Společnost zapsaná v OR u MS v Praze, oddíl C, vložka 12345")
    with col2:
        dodavatel_ico = st.text_input("IČ dodavatele", value="22325611")
        dodavatel_dic = st.text_input("DIČ dodavatele", value="CZ22325611")
        platce_dph = st.checkbox("Dodavatel je plátce DPH", value=True)

    st.header("2. Informace o odběrateli")
    col3, col4 = st.columns(2)
    with col3:
        odberatel_nazev = st.text_input("Název odběratele", value="MICRO-STAR INTERNATIONAL CO., LTD")
        odberatel_adresa = st.text_area("Sídlo odběratele", value="Lide St. 69, Zhonghe Dist.\n235 New Taipei City, Taiwan")
    with col4:
        odberatel_ico = st.text_input("IČ odběratele", value="22178368")
        odberatel_dic = st.text_input("DIČ odběratele", value="")

    st.header("3. Podrobnosti faktury")
    col5, col6 = st.columns(2)
    with col5:
        cislo_faktury = st.text_input("Číslo faktury", value="2600011")
        var_symbol = st.text_input("Variabilní symbol", value=cislo_faktury)
        forma_uhrady = st.radio("Forma úhrady", ["Převodem", "Hotově"])
        cislo_uctu = st.text_input("Číslo účtu", value="6694379349 / 0800")
        iban = st.text_input("IBAN (pro QR platbu)", value="CZ00080000006694379349")
    with col6:
        datum_vystaveni = st.date_input("Datum vystavení", value=date.today())
        datum_splatnosti = st.date_input("Datum splatnosti")
        datum_zdaneni = st.date_input("Datum zdanitelného plnění", value=datum_vystaveni)

    st.header("4. Položky faktury")
    typ_ceny = st.radio("Zadané ceny jsou:", ["Bez DPH", "Včetně DPH"])
    vychozi_data = pd.DataFrame([{"Název položky": "1Q notebook exposure", "Cena (Kč)": 60000.0, "DPH (%)": 21}])
    polozky_df = st.data_editor(vychozi_data, num_rows="dynamic", width='stretch')

    # --- TLAČÍTKO PRO GENEROVÁNÍ ---
    if st.button("🚀 Vygenerovat a odeslat fakturu", type="primary"):
        try:
            pdf = FPDF()
            pdf.add_page()
            # FPDF používá defaultně Helveticu, která je bezproblémová
            pdf.set_font("Helvetica", 'B', 14)
            pdf.cell(200, 10, txt=cisty_text(f"FAKTURA - DANOVY DOKLAD c. {cislo_faktury}"), ln=True)
            pdf.set_font("Helvetica", size=10)
            pdf.cell(200, 5, txt=cisty_text(f"Variabilni symbol: {var_symbol}"), ln=True)
            pdf.cell(200, 10, txt="", ln=True)

            pdf.set_font("Helvetica", 'B', 10)
            pdf.cell(95, 5, txt=cisty_text("DODAVATEL:"), ln=0)
            pdf.cell(95, 5, txt=cisty_text("ODBERATEL:"), ln=1)
            pdf.set_font("Helvetica", size=10)
            start_y = pdf.get_y()
            status_dph = "Platce DPH" if platce_dph else "Neplatce DPH"
            
            pdf.set_xy(10, start_y)
            pdf.multi_cell(90, 5, txt=cisty_text(f"{dodavatel_nazev}\n{dodavatel_adresa}\nIC: {dodavatel_ico} | DIC: {dodavatel_dic}\n{status_dph}\n{dodavatel_rejstrik}"))
            y1 = pdf.get_y()
            pdf.set_xy(105, start_y)
            pdf.multi_cell(90, 5, txt=cisty_text(f"{odberatel_nazev}\n{odberatel_adresa}\nIC: {odberatel_ico} | DIC: {odberatel_dic}"))
            y2 = pdf.get_y()
            pdf.set_y(max(y1, y2) + 10)

            pdf.cell(100, 5, txt=cisty_text(f"Datum vystaveni: {datum_vystaveni.strftime('%d.%m.%Y')}"), ln=0)
            pdf.cell(100, 5, txt=cisty_text(f"Forma uhrady: {forma_uhrady}"), ln=1)
            if forma_uhrady == "Převodem":
                pdf.cell(100, 5, txt=cisty_text(f"IBAN: {iban}"), ln=0)
                pdf.cell(100, 5, txt=cisty_text(f"Cislo uctu: {cislo_uctu}"), ln=1)
            
            pdf.cell(200, 10, txt="", ln=True)
            pdf.set_font("Helvetica", 'B', 10)
            pdf.cell(90, 8, txt=cisty_text("Polozka"), border=1)
            pdf.cell(35, 8, txt=cisty_text("Zaklad"), border=1, align='R')
            pdf.cell(25, 8, txt=cisty_text("DPH %"), border=1, align='R')
            pdf.cell(40, 8, txt=cisty_text("Celkem"), border=1, align='R', ln=True)
            
            pdf.set_font("Helvetica", size=10)
            celkem_final = 0.0
            for _, row in polozky_df.iterrows():
                nazev = str(row.get("Název položky", ""))
                cena = float(row.get("Cena (Kč)", 0.0))
                dph_sazba = float(row.get("DPH (%)", 0.0))
                if typ_ceny == "Bez DPH":
                    zaklad = cena
                    polozka_celkem = zaklad * (1 + dph_sazba/100) if platce_dph else zaklad
                else:
                    polozka_celkem = cena
                    zaklad = polozka_celkem / (1 + dph_sazba/100) if platce_dph else polozka_celkem
                celkem_final += polozka_celkem
                pdf.cell(90, 8, txt=cisty_text(nazev[:45]), border=1)
                pdf.cell(35, 8, txt=cisty_text(format_cena(zaklad)), border=1, align='R')
                pdf.cell(25, 8, txt=cisty_text(f"{dph_sazba:.0f}%"), border=1, align='R')
                pdf.cell(40, 8, txt=cisty_text(format_cena(polozka_celkem)), border=1, align='R', ln=True)

            pdf.set_font("Helvetica", 'B', 12)
            pdf.cell(200, 15, txt=cisty_text(f"CELKEM K UHRADE: {format_cena(celkem_final)} Kc"), ln=True)

            if forma_uhrady == "Převodem" and iban:
                spayd = f"SPD*1.0*ACC:{iban}*AM:{celkem_final:.2f}*CC:CZK*X-VS:{var_symbol}"
                qr = qrcode.make(spayd)
                qr.save("temp_qr.png")
                pdf.image("temp_qr.png", x=10, y=pdf.get_y(), w=35)
                os.remove("temp_qr.png")

            soubor_nazev = f"faktura_{cislo_faktury}.pdf"
            pdf.output(soubor_nazev)

            # Uložení do paměti pro stabilní stažení
            with open(soubor_nazev, "rb") as f:
                st.session_state['pdf_data'] = f.read()
                st.session_state['pdf_name'] = soubor_nazev

            if odeslat_emailem(soubor_nazev, cislo_faktury, odberatel_nazev):
                st.success("✅ Faktura byla úspěšně vygenerována a odeslána na e-mail!")
            else:
                st.warning("⚠️ Faktura se vygenerovala, ale nepodařilo se ji odeslat e-mailem.")

        except Exception as e:
            st.error(f"Při generování došlo k chybě: {e}")

    # --- TLAČÍTKO PRO STAŽENÍ ---
    if 'pdf_data' in st.session_state:
        st.download_button(
            label="📥 Stáhnout fakturu (PDF)",
            data=st.session_state['pdf_data'],
            file_name=st.session_state['pdf_name'],
            mime="application/pdf",
            type="primary"
        )
