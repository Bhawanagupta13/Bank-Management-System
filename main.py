
import json
import secrets
import string
import re
from pathlib import Path
from datetime import datetime

import streamlit as st


# ==================================================
# BANK CLASS - BACKEND LOGIC
# ==================================================

class Bank:

    database = Path(__file__).parent / "data.json"
    MAX_DEPOSIT = 10000

    @classmethod
    def load_data(cls):

        if not cls.database.exists():
            cls.save_data([])

        try:
            with open(cls.database, "r") as fs:
                data = json.load(fs)

            if not isinstance(data, list):
                raise ValueError("Invalid database format")

            return data

        except (json.JSONDecodeError, OSError, ValueError) as err:
            raise RuntimeError(
                f"Unable to read database: {err}"
            )

    @classmethod
    def update_data(cls, data):

        temp_file = cls.database.with_suffix(".tmp")

        with open(temp_file, "w") as fs:
            json.dump(data, fs, indent=4)

        temp_file.replace(cls.database)

    @classmethod
    def save_data(cls, data):
        cls.update_data(data)

    @staticmethod
    def account_generate():

        characters = string.ascii_uppercase + string.digits

        return "".join(
            secrets.choice(characters) for _ in range(10)
        )

    @classmethod
    def create_account(cls, name, age, email, pin):

        name = name.strip()
        email = email.strip()

        if not name:
            return False, "Name cannot be empty."

        if age < 18:
            return False, "Age must be 18 or above."

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ):
            return False, "Please enter a valid email."

        if not pin.isdigit() or len(pin) != 4:
            return False, "PIN must contain exactly 4 digits."

        data = cls.load_data()

        account_number = cls.account_generate()

        while any(
            account["accountNo"] == account_number
            for account in data
        ):
            account_number = cls.account_generate()

        info = {
            "name": name,
            "age": age,
            "email": email,
            "pin": pin,
            "accountNo": account_number,
            "balance": 0,
            "transactions": []
        }

        data.append(info)
        cls.update_data(data)

        return True, account_number

    @classmethod
    def authenticate(cls, account_number, pin):

        data = cls.load_data()

        for account in data:

            if account["accountNo"] == account_number:

                if str(account["pin"]) == pin:
                    return True, account

                return False, None

        return False, None

    @classmethod
    def get_account(cls, account_number):

        data = cls.load_data()

        for account in data:

            if account["accountNo"] == account_number:
                return account

        return None

    @staticmethod
    def add_transaction(account, transaction_type, amount):

        if "transactions" not in account:
            account["transactions"] = []

        account["transactions"].append({
            "type": transaction_type,
            "amount": amount,
            "date": datetime.now().strftime(
                "%d-%m-%Y %I:%M %p"
            )
        })

    @classmethod
    def deposit_money(cls, account_number, amount):

        data = cls.load_data()

        for account in data:

            if account["accountNo"] == account_number:

                if amount <= 0:
                    return False, "Amount must be greater than zero."

                if amount > cls.MAX_DEPOSIT:
                    return False, "Maximum deposit limit is ₹10,000."

                account["balance"] += amount

                cls.add_transaction(
                    account, "Deposit", amount
                )

                cls.update_data(data)

                return True, "Money deposited successfully!"

        return False, "Account not found."

    @classmethod
    def withdraw_money(cls, account_number, amount):

        data = cls.load_data()

        for account in data:

            if account["accountNo"] == account_number:

                if amount <= 0:
                    return False, "Enter a valid amount."

                if amount > account["balance"]:
                    return False, "Insufficient account balance."

                account["balance"] -= amount

                cls.add_transaction(
                    account, "Withdrawal", amount
                )

                cls.update_data(data)

                return True, "Money withdrawn successfully!"

        return False, "Account not found."

    @classmethod
    def update_details(
        cls, account_number, name, email, pin
    ):

        data = cls.load_data()

        for account in data:

            if account["accountNo"] == account_number:

                if name.strip():
                    account["name"] = name.strip()

                if email.strip():

                    email = email.strip()

                    if not re.fullmatch(
                        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
                    ):
                        return False, "Invalid email address."

                    account["email"] = email

                if pin:

                    if not pin.isdigit() or len(pin) != 4:
                        return False, "PIN must contain 4 digits."

                    account["pin"] = pin

                cls.update_data(data)

                return True, "Details updated successfully!"

        return False, "Account not found."

    @classmethod
    def delete_account(cls, account_number, pin):

        data = cls.load_data()

        for account in data:

            if account["accountNo"] == account_number:

                if str(account["pin"]) != pin:
                    return False, "Incorrect PIN."

                data.remove(account)

                cls.update_data(data)

                return True, "Account deleted successfully!"

        return False, "Account not found."


# ==================================================
# STREAMLIT CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Bank Management System",
    page_icon="🏦",
    layout="wide"
)


# ==================================================
# SESSION STATE
# ==================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "account_no" not in st.session_state:
    st.session_state.account_no = None


# ==================================================
# APPLICATION HEADER
# ==================================================

st.title("🏦 Bank Management System")

st.write(
    "Welcome to your digital banking application. "
    "Manage your account and transactions in one place."
)

st.divider()


# ==================================================
# SIDEBAR MENU
# ==================================================

st.sidebar.title("🏦 Banking Menu")

if st.session_state.logged_in:

    menu = st.sidebar.radio(
        "Choose an operation",
        [
            "Dashboard",
            "Deposit Money",
            "Withdraw Money",
            "Account Details",
            "Update Details",
            "Transaction History",
            "Delete Account"
        ]
    )

    if st.sidebar.button(
        "Logout",
        use_container_width=True
    ):

        st.session_state.logged_in = False
        st.session_state.account_no = None

        st.rerun()

else:

    menu = st.sidebar.radio(
        "Choose an operation",
        [
            "Login",
            "Create Account"
        ]
    )


# ==================================================
# DATABASE ERROR HANDLING
# ==================================================

try:
    Bank.load_data()

except RuntimeError as err:
    st.error(str(err))
    st.stop()


# ==================================================
# CREATE ACCOUNT
# ==================================================

if menu == "Create Account":

    st.header("📝 Create Your Bank Account")

    with st.form("create_account_form"):

        name = st.text_input("Full Name")

        age = st.number_input(
            "Age",
            min_value=1,
            max_value=120,
            value=18
        )

        email = st.text_input("Email Address")

        pin = st.text_input(
            "Create 4-digit PIN",
            type="password",
            max_chars=4
        )

        submit = st.form_submit_button(
            "Create Account",
            use_container_width=True
        )

        if submit:

            try:

                success, result = Bank.create_account(
                    name, age, email, pin
                )

                if success:

                    st.success("Account created successfully!")

                    st.info(
                        f"Your Account Number: {result}"
                    )

                    st.warning(
                        "Please save your account number "
                        "and remember your PIN."
                    )

                else:
                    st.error(result)

            except RuntimeError as err:
                st.error(str(err))


# ==================================================
# LOGIN
# ==================================================

elif menu == "Login":

    st.header("🔐 Customer Login")

    with st.form("login_form"):

        account_number = st.text_input(
            "Account Number"
        )

        pin = st.text_input(
            "Enter PIN",
            type="password",
            max_chars=4
        )

        submit = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if submit:

            try:

                success, account = Bank.authenticate(
                    account_number.strip(), pin
                )

                if success:

                    st.session_state.logged_in = True

                    st.session_state.account_no = (
                        account_number.strip()
                    )

                    st.success("Login successful!")

                    st.rerun()

                else:
                    st.error(
                        "Invalid account number or PIN."
                    )

            except RuntimeError as err:
                st.error(str(err))


# ==================================================
# AUTHENTICATION CHECK
# ==================================================

elif st.session_state.logged_in:

    account = Bank.get_account(
        st.session_state.account_no
    )

    if account is None:

        st.session_state.logged_in = False
        st.session_state.account_no = None

        st.error("Account not found. Please login again.")
        st.stop()

    # ----------------------------------------------
    # DASHBOARD
    # ----------------------------------------------

    if menu == "Dashboard":

        st.header(f"Welcome back, {account['name']}! 👋")

        st.subheader("Account Overview")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Available Balance",
                f"₹{account['balance']:,}"
            )

        with col2:
            st.metric(
                "Account Age",
                f"{account['age']} years"
            )

        with col3:
            st.metric(
                "Transactions",
                len(account.get("transactions", []))
            )

        st.divider()

        st.subheader("Account Information")

        st.write(f"**Name:** {account['name']}")
        st.write(f"**Email:** {account['email']}")
        st.write(
            f"**Account Number:** {account['accountNo']}"
        )

    # ----------------------------------------------
    # DEPOSIT MONEY
    # ----------------------------------------------

    elif menu == "Deposit Money":

        st.header("💰 Deposit Money")

        st.info(
            f"Current Balance: ₹{account['balance']:,}"
        )

        with st.form("deposit_form"):

            amount = st.number_input(
                "Enter Amount (₹)",
                min_value=1,
                max_value=Bank.MAX_DEPOSIT,
                value=100,
                step=100
            )

            submit = st.form_submit_button(
                "Deposit Money",
                use_container_width=True
            )

            if submit:

                try:

                    success, message = Bank.deposit_money(
                        st.session_state.account_no,
                        amount
                    )

                    if success:
                        st.success(message)
                        st.rerun()

                    else:
                        st.error(message)

                except RuntimeError as err:
                    st.error(str(err))

    # ----------------------------------------------
    # WITHDRAW MONEY
    # ----------------------------------------------

    elif menu == "Withdraw Money":

        st.header("💸 Withdraw Money")

        st.info(
            f"Available Balance: ₹{account['balance']:,}"
        )

        with st.form("withdraw_form"):

            amount = st.number_input(
                "Enter Amount (₹)",
                min_value=1,
                value=100,
                step=100
            )

            submit = st.form_submit_button(
                "Withdraw Money",
                use_container_width=True
            )

            if submit:

                try:

                    success, message = Bank.withdraw_money(
                        st.session_state.account_no,
                        amount
                    )

                    if success:
                        st.success(message)
                        st.rerun()

                    else:
                        st.error(message)

                except RuntimeError as err:
                    st.error(str(err))

    # ----------------------------------------------
    # ACCOUNT DETAILS
    # ----------------------------------------------

    elif menu == "Account Details":

        st.header("👤 Account Details")

        st.write(f"**Name:** {account['name']}")
        st.write(f"**Age:** {account['age']}")
        st.write(f"**Email:** {account['email']}")

        st.write(
            f"**Account Number:** {account['accountNo']}"
        )

        st.write(
            f"**Balance:** ₹{account['balance']:,}"
        )

    # ----------------------------------------------
    # UPDATE DETAILS
    # ----------------------------------------------

    elif menu == "Update Details":

        st.header("⚙️ Update Account Details")

        st.caption(
            "Leave a field empty if you do not want to change it."
        )

        with st.form("update_form"):

            name = st.text_input(
                "New Name",
                value=account["name"]
            )

            email = st.text_input(
                "New Email",
                value=account["email"]
            )

            pin = st.text_input(
                "New PIN (leave empty to keep current PIN)",
                type="password",
                max_chars=4
            )

            submit = st.form_submit_button(
                "Update Details",
                use_container_width=True
            )

            if submit:

                try:

                    success, message = Bank.update_details(
                        st.session_state.account_no,
                        name if name != account["name"] else "",
                        email if email != account["email"] else "",
                        pin
                    )

                    if success:
                        st.success(message)
                        st.rerun()

                    else:
                        st.error(message)

                except RuntimeError as err:
                    st.error(str(err))

    # ----------------------------------------------
    # TRANSACTION HISTORY
    # ----------------------------------------------

    elif menu == "Transaction History":

        st.header("📋 Transaction History")

        transactions = account.get("transactions", [])

        if transactions:

            st.dataframe(
                transactions,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No transactions available yet.")

    # ----------------------------------------------
    # DELETE ACCOUNT
    # ----------------------------------------------

    elif menu == "Delete Account":

        st.header("🗑️ Delete Bank Account")

        st.warning(
            "Deleting your account is permanent. "
            "Your account information will be removed."
        )

        with st.form("delete_form"):

            pin = st.text_input(
                "Enter your PIN to confirm",
                type="password",
                max_chars=4
            )

            confirm = st.checkbox(
                "I understand and want to delete my account."
            )

            submit = st.form_submit_button(
                "Delete Account",
                disabled=not confirm
            )

            if submit:

                try:

                    success, message = Bank.delete_account(
                        st.session_state.account_no,
                        pin
                    )

                    if success:

                        st.session_state.logged_in = False
                        st.session_state.account_no = None

                        st.success(message)
                        st.rerun()

                    else:
                        st.error(message)

                except RuntimeError as err:
                    st.error(str(err))


else:

    st.info("Please login or create an account to continue.")
