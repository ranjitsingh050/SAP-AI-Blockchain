import pandas as pd
import requests
import json
from gen_ai_hub.proxy.native.openai import ChatOpenAI

# ========= CONFIG ==========
EXCEL_PATH = "Supplier.xlsx"

# API Key from SAP API Hub
API_KEY = "HQuF1dfvSU4WKgk2ujox6WwAONq8Grjs"

# Base URL
BASE_URL = "https://my426318.s4hana.cloud.sap/sap/opu/odata/sap/API_BUSINESS_PARTNER"

# Entity
ENTITY = "A_Supplier"
ENDPOINT = f"{BASE_URL}/{ENTITY}"

HEADERS = {
    "APIKey": API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json"
}

# SAP GenAI Hub (LLM)
llm = ChatOpenAI(model="gpt-35-turbo", temperature=0)

# ========= STEP 1: Read Excel ==========
df = pd.read_excel(EXCEL_PATH)

# ========= STEP 2: Validate / Clean with LLM ==========
def clean_with_ai(supplier_row):
    prompt = f"""
    Clean and validate the following supplier data for SAP S/4HANA.
    Ensure proper formatting of address, email, phone, and supplier name.
    Output as JSON with keys: Supplier, CompanyCode, SupplierName, StreetName, TelephoneNumber, EmailAddress.
    
    Data: {supplier_row.to_dict()}
    """
    resp = llm.invoke(prompt)
    try:
        return json.loads(resp.content)  # Parse JSON safely
    except:
        return supplier_row.to_dict()

# ========= STEP 3: Push to S/4HANA ==========
for _, row in df.iterrows():
    cleaned = clean_with_ai(row)
    supplier_id = str(cleaned["Supplier"])
    
    payload = {
        "Supplier": supplier_id,
        "CompanyCode": str(cleaned.get("CompanyCode", "")),
        "SupplierName": cleaned.get("SupplierName", ""),
        "StreetName": cleaned.get("StreetName", ""),
        "TelephoneNumber": cleaned.get("TelephoneNumber", ""),
        "EmailAddress": cleaned.get("EmailAddress", "")
    }

    check_url = f"{ENDPOINT}('{supplier_id}')"
    res = requests.get(check_url, headers=HEADERS)

    if res.status_code == 200:
        print(f"🔄 Updating supplier {supplier_id}")
        requests.patch(check_url, headers=HEADERS, json=payload)
    else:
        print(f"➕ Inserting new supplier {supplier_id}")
        requests.post(ENDPOINT, headers=HEADERS, json=payload)
