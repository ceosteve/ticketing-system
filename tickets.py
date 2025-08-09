"""
Integrated Ticketing app with Tkinter GUI + backend logic.
Save as ticketing_app.py and run: python ticketing_app.py
"""

import tkinter as tk
from tkinter import messagebox
import hashlib
import os
import random
import csv
import uuid
import logging

# ------------------------------
# Logging setup
# ------------------------------
logging.basicConfig(
    filename="tickets_data.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ------------------------------
# Backend classes (corrected)
# ------------------------------
class SeatBookingSystem:
    def __init__(self):
        self.seat_map = self.create_seat_map()
        self.booked_seats = []                 # in-memory buffer for current session bookings (list of tuples)
        self.csv_file = "booked_seats.csv"
        self.users_file = "users.csv"
        self.users = {}                        # email -> hashed_password
        self.logged_in_user = None
        # load persisted data
        self.load_booked_seats()
        self.load_users()

    def hash_password(self, password):
        """Hash password using sha256 (ok for learning; PBKDF2/bcrypt better for production)."""
        return hashlib.sha256(password.encode()).hexdigest()

    # ---------------- Users persistence and auth ----------------
    def create_account(self, email, password):
        email = email.strip().lower()
        if email in self.users:
            logging.warning(f"Create account failed: {email} already exists")
            return False, "Account already exists"
        self.users[email] = self.hash_password(password)
        logging.info(f"New account created: {email}")
        # persist immediately
        self.save_users_to_file()
        return True, "Account created successfully"

    def login(self, email, password):
        email = email.strip().lower()
        hashed = self.hash_password(password)
        # ensure latest file loaded
        self.load_users()
        if self.users.get(email) == hashed:
            self.logged_in_user = email
            logging.info(f"User logged in: {email}")
            return True, "Login successful"
        return False, "Invalid credentials"

    def save_users_to_file(self):
        """Write the users dict to CSV replacing (email,password_hash)."""
        file_exists = os.path.exists(self.users_file)
        with open(self.users_file, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["email", "password"])
            for email, pwd_hash in self.users.items():
                writer.writerow([email, pwd_hash])
        logging.info("User data saved to CSV")

    def load_users(self):
        """Load users from CSV into self.users."""
        if not os.path.exists(self.users_file):
            return
        with open(self.users_file, "r", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                if "email" in row and "password" in row:
                    self.users[row["email"].strip().lower()] = row["password"]

    # ---------------- Seat map + booking ----------------
    def create_seat_map(self):
        seat_map = {}
        for section_num in range(1, 21):
            seat_map[section_num] = {
                "upper": list(range(1, 301)),
                "middle": list(range(1, 301)),
                "lower": list(range(1, 401))
            }
        return seat_map

    def generate_random_seat(self):
        """Return a seat triple + ticket id: (section, segment, seat_number, ticket_id)."""
        # pick a section that has available seats
        sections_with_space = [s for s in self.seat_map if any(self.seat_map[s][seg] for seg in self.seat_map[s])]
        if not sections_with_space:
            return None  # no seats left

        section = random.choice(sections_with_space)
        segment = random.choice([seg for seg in self.seat_map[section] if self.seat_map[section][seg]])
        available_seats = self.seat_map[section][segment]

        seat_number = random.choice(available_seats)
        available_seats.remove(seat_number)

        ticket_id = str(uuid.uuid4())[:8]  # 8-char id
        return [section, segment, seat_number, ticket_id]

    def save_booked_seats(self):
        """Append current session booked seats to CSV. Each entry: section,segment,seat_number,ticket_id,username"""
        file_exists = os.path.exists(self.csv_file)
        with open(self.csv_file, "a", newline="") as file:
            writer = csv.writer(file)
            if not file_exists or os.stat(self.csv_file).st_size == 0:
                writer.writerow(["SECTION", "SEGMENT", "SEAT_NUMBER", "TICKET_ID", "BOOKED_BY"])
            for seat in self.booked_seats:
                section, segment, seat_number, ticket_id = seat
                booked_by = self.logged_in_user or "guest"
                writer.writerow([section, segment, seat_number, ticket_id, booked_by])
                logging.info(f"Seat saved: {section},{segment},{seat_number} ticket:{ticket_id} by {booked_by}")

    def load_booked_seats(self):
        """When starting, mark seats from CSV as unavailable so they won't be double-booked."""
        if not os.path.exists(self.csv_file):
            return
        with open(self.csv_file, "r", newline="") as file:
            reader = csv.reader(file)
            next(reader, None)  # skip header if any
            for row in reader:
                if len(row) < 4:
                    continue
                try:
                    section = int(row[0])
                    segment = row[1]
                    seat_number = int(row[2])
                except (ValueError, IndexError):
                    continue
                # try removing seat from seat_map if still present
                if section in self.seat_map and segment in self.seat_map[section]:
                    if seat_number in self.seat_map[section][segment]:
                        self.seat_map[section][segment].remove(seat_number)

# ------------------------------
# TicketPayment extends SeatBookingSystem
# (keeps payment & finalize logic)
# ------------------------------
class TicketPayment(SeatBookingSystem):
    def __init__(self):
        super().__init__()
        self.ticket_price = 300
        self.total_payable = 0

    def make_payment(self):
        if not self.booked_seats:
            return False, "No tickets to pay for"
        tickets_num = len(self.booked_seats)
        tickets_cost = tickets_num * self.ticket_price
        self.total_payable += tickets_cost
        logging.info(f"Payment: KES {tickets_cost} by {self.logged_in_user or 'guest'}")
        return True, tickets_cost

    def finalize_booking(self):
        # Save and clear booked seats buffer
        if not self.booked_seats:
            return False, "No booked seats to finalize"
        self.save_booked_seats()
        self.booked_seats.clear()
        return True, "Booking finalized and saved"


# ------------------------------
# Tkinter GUI integration
# ------------------------------
class TicketingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ticketing Login")
        self.root.geometry("420x320")
        # backend instance
        self.backend = TicketPayment()

        # Login/create account UI
        tk.Label(root, text="Welcome to Ticketing", font=("Arial", 16)).pack(pady=10)

        tk.Label(root, text="Email:").pack()
        self.email_entry = tk.Entry(root, width=40)
        self.email_entry.pack()

        tk.Label(root, text="Password:").pack()
        self.password_entry = tk.Entry(root, show="*", width=40)
        self.password_entry.pack()

        self.status_label = tk.Label(root, text="", fg="red")
        self.status_label.pack(pady=6)

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=6)

        tk.Button(btn_frame, text="Login", width=12, command=self.login).grid(row=0, column=0, padx=6)
        tk.Button(btn_frame, text="Create Account", width=12, command=self.create_account).grid(row=0, column=1, padx=6)
        tk.Button(btn_frame, text="Quit", width=12, command=self.quit_app).grid(row=0, column=2, padx=6)

    # ---------------- UI handlers ----------------
    def create_account(self):
        email = self.email_entry.get().strip().lower()
        password = self.password_entry.get().strip()
        if not email or not password:
            self.status_label.config(text="Email and password required", fg="red")
            return
        ok, msg = self.backend.create_account(email, password)
        if ok:
            self.status_label.config(text=msg, fg="green")
            messagebox.showinfo("Account", msg)
        else:
            self.status_label.config(text=msg, fg="red")
            messagebox.showerror("Account", msg)

    def login(self):
        email = self.email_entry.get().strip().lower()
        password = self.password_entry.get().strip()
        if not email or not password:
            self.status_label.config(text="Email and password required", fg="red")
            return
        ok, msg = self.backend.login(email, password)
        if ok:
            self.status_label.config(text="", fg="green")
            messagebox.showinfo("Login", msg)
            # open dashboard
            self.open_dashboard()
        else:
            self.status_label.config(text=msg, fg="red")
            messagebox.showerror("Login", msg)

    def quit_app(self):
        # ensure users saved before quitting (already saved in create_account, but safe)
        self.backend.save_users_to_file()
        self.root.quit()

    # ---------------- Dashboard window ----------------
    def open_dashboard(self):
        self.root.withdraw()  # hide login window
        dash = tk.Toplevel()
        dash.title("Ticket Booking Dashboard")
        dash.geometry("700x480")

        tk.Label(dash, text=f"Welcome, {self.backend.logged_in_user}", font=("Arial", 14)).pack(pady=8)

        # Bookings area
        frame = tk.Frame(dash)
        frame.pack(padx=10, pady=10, fill="x")

        tk.Label(frame, text="Number of tickets:").grid(row=0, column=0, sticky="w")
        self.num_entry = tk.Entry(frame, width=8)
        self.num_entry.grid(row=0, column=1, padx=6)

        tk.Button(frame, text="Book Random Seats", command=self.book_random_seats).grid(row=0, column=2, padx=8)

        # Listbox to show current session booked seats
        tk.Label(dash, text="Session Booked Seats:").pack(anchor="w", padx=12)
        self.listbox = tk.Listbox(dash, width=80, height=10)
        self.listbox.pack(padx=12, pady=6)

        # Payment and finalize
        pay_frame = tk.Frame(dash)
        pay_frame.pack(pady=8)
        tk.Button(pay_frame, text="Pay & Finalize Booking", command=self.pay_and_finalize, width=20).grid(row=0, column=0, padx=6)
        tk.Button(pay_frame, text="Clear Session (no save)", command=self.clear_session, width=20).grid(row=0, column=1, padx=6)
        tk.Button(pay_frame, text="Logout", command=lambda: self.logout(dash)).grid(row=0, column=2, padx=6)

        # Show remaining seats summary
        self.summary_label = tk.Label(dash, text=self.get_summary_text(), justify="left")
        self.summary_label.pack(pady=8, padx=12, anchor="w")

        dash.protocol("WM_DELETE_WINDOW", lambda: self.logout(dash))

    def get_summary_text(self):
        # quick summary: total available seats
        total = 0
        for s in self.backend.seat_map.values():
            for seg in s.values():
                total += len(seg)
        return f"Available seats remaining: {total}"

    def book_random_seats(self):
        # book N seats using backend.generate_random_seat
        try:
            n = int(self.num_entry.get().strip())
            if n <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Input", "Enter a positive integer for number of tickets")
            return

        # check availability
        available_count = 0
        for s in self.backend.seat_map.values():
            for seg in s.values():
                available_count += len(seg)
        if n > available_count:
            messagebox.showerror("Error", f"Only {available_count} seats available")
            return

        # generate seats and append to backend.booked_seats (session buffer)
        for _ in range(n):
            seat = self.backend.generate_random_seat()
            if seat is None:
                messagebox.showwarning("Warning", "No more seats available")
                break
            self.backend.booked_seats.append(seat)
            section, segment, seat_number, ticket_id = seat
            self.listbox.insert(tk.END, f"Section {section}, {segment}, Seat {seat_number} — TicketID: {ticket_id}")

        # update summary label
        self.summary_label.config(text=self.get_summary_text())
        logging.info(f"{self.backend.logged_in_user} booked {n} seats in session (not yet finalized)")

    def clear_session(self):
        # release booked seats back to seat_map (undo) and clear listbox/buffer
        for seat in self.backend.booked_seats:
            section, segment, seat_number, _ = seat
            # re-add seat number to seat_map at the correct segment (keep order unimportant)
            self.backend.seat_map[section][segment].append(seat_number)
        self.backend.booked_seats.clear()
        self.listbox.delete(0, tk.END)
        self.summary_label.config(text=self.get_summary_text())
        messagebox.showinfo("Session Cleared", "Current session bookings cleared (not saved).")
        logging.info(f"{self.backend.logged_in_user} cleared session bookings")

    def pay_and_finalize(self):
        ok, result = self.backend.make_payment()
        if not ok:
            messagebox.showwarning("No Tickets", result)
            return
        cost = result
        # In a real app you'd handle payment processing here (M-Pesa, Card)
        # For this demo we just finalize (save) the booking
        success, msg = self.backend.finalize_booking()
        if success:
            messagebox.showinfo("Payment & Saved", f"Payment KES {cost} processed. Booking saved.")
            self.listbox.delete(0, tk.END)
            self.summary_label.config(text=self.get_summary_text())
        else:
            messagebox.showerror("Error", msg)

    def logout(self, dash_window):
        # safe cleanup, ensure users saved
        self.backend.save_users_to_file()
        dash_window.destroy()
        self.root.deiconify()  # show login window again
        # clear input boxes
        self.email_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)
        self.status_label.config(text="Logged out", fg="green")


# ------------------------------
# Run the app
# ------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = TicketingApp(root)
    root.mainloop()
