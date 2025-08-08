import hashlib
import os.path
import random
import csv
import uuid
import  logging


logging.basicConfig(
    filename= "tickets_data.log",
    level= logging.INFO,
    format= "%(asctime)s - %(levelname)s - %(message)s"
    )


class SeatBookingSystem:
    def __init__(self):
        self.seat_map = self.create_seat_map()
        self.booked_seats = []
        self.csv_file = "booked_seats.csv"
        self.users_file = "users.csv"
        self.users = {}
        self.logged_in_user = None
        self.load_booked_seats()
        self.load_users()


#Generate password
    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def create_account(self, email, password):
        if email in self.users:
            logging.warning("User tried creating an account that already exists")
            print("Account already exists")
            return False
        self.users[email] = self.hash_password(password)
        logging.info(f"new account created{email}")
        print("Account created successfully")


    def login(self,email,password):
        hashed = self.hash_password(password)
        if self.users.get(email)==hashed:
            self.logged_in_user = email
            logging.info("A user logged in")
            print("Login successful")


    def save_users_to_file(self):
        file_exists = os.path.exists(self.users_file)
        with open(self.users_file, "a", newline="") as file:
            writer = csv.writer(file)
            if not file_exists or os.stat(self.users_file).st_size==0:
                writer.writerow(['email', 'password'])
            for email, pswd in  self.users.items():
                writer.writerow([email,pswd])
        logging.info("user data saved to csv file")


    def load_users(self):
        if not os.path.exists(self.users_file):
            return
        with open(self.users_file, "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                self.users[row['email']] = row['password']


    def create_seat_map(self):
        seat_map = {}
        for section_num in range(1,21):
            section_key = section_num
            seat_map[section_key]= {
                "upper": list(range(1,301)),
                "middle": list(range(1,301)),
                "lower": list(range(1,401))
            }
        return seat_map


    def generate_random_seat(self):
        section = random.choice(list(self.seat_map.keys()))
        segment = random.choice(list(self.seat_map[section].keys()))
        available_seats = self.seat_map[section][segment]

        if not available_seats:
            return self.generate_random_seat()


        seat_number = random.choice(available_seats)
        available_seats.remove(seat_number)

        ticket_id = str(uuid.uuid4())[:8] # this creates an 8 character ID

        return [section, segment, seat_number, ticket_id]


    def booking_seat(self):
        while True:
            book_a_seat = input("want to book a seat? yes/no:").lower()
            if book_a_seat == "yes":
                seat = self.generate_random_seat()
                self.booked_seats.append(seat)
                print(f"The seat you have booked is {seat[2]} in segment {seat[1]} of section {seat[0]}")
            elif book_a_seat == "no":
                print("Thank you for visiting this site")
                exit()
            else:
                print("enter correct option")

            self.save_booked_seats()
            self.booked_seats.clear()


    def save_booked_seats(self):
        file_exists = os.path.exists(self.csv_file)
        with open(self.csv_file, "a", newline ="") as file:
            writer = csv.writer(file)
            if not file_exists or os.stat(self.csv_file).st_size==0:
                writer.writerow(['SECTION', 'SEGMENT','SEAT_NUMBER', 'TICKET_ID'])
            writer.writerows(self.booked_seats)
        logging.info("Booked seats info saved")
        print("Booked seats information saved successfully")


    def load_booked_seats(self):
        if not self.csv_file or not os.path.exists(self.csv_file):
            return

        with open(self.csv_file, "r") as file:
            reader = csv.reader(file)
            next(reader, None)
            for row in reader:
                if len(row)<4:
                    # print(f"skipping invalid row in csv:{row}")
                    continue
                try:
                    section = int(row[0])
                    segment = row[1]
                    seat_number = int(row[2])
                    ticket_id= row[3]
                except ValueError:
                    print(f"skipping invalid row in csv :{row}")
                    continue

                if seat_number in self.seat_map[section][segment]:
                    self.seat_map[section][segment].remove(seat_number)



class TicketPayment(SeatBookingSystem):
    def __init__(self):
        super().__init__()

        self.ticket_price = 300
        self.total_payable = 0


    def booking_seat(self):
        while True:
            try:
                book_a_seat = input("want to book a seat? yes/no:").lower()
                if book_a_seat == "yes":
                    tickets_quantity = int(input("How many tickets do you wan to purchase? "))

                    for _ in range(tickets_quantity):
                        seat = self.generate_random_seat()
                        self.booked_seats.append(seat)
                        print(f"The seat you have booked is {seat[2]} in segment {seat[1]} of section {seat[0]}")
                elif book_a_seat == "no":
                    print("Thank you for visiting this site")
                    exit()

            except ValueError:
                logging.error("User entered wrong choice for booking a seat")
                print("Enter choice yes/no")

            try:
                pay_ticket = input("Do you want to proceed to payment? yes/no: ")
                if pay_ticket == "yes":
                    self.finalize_booking()

            except ValueError:
                print("Invalid choice. Please enter yes/no")

            else:
                print("enter correct option( yes/no)")
            logging.info(f" user booked seats and paid for them")

    def make_payment(self):
        if not self.booked_seats:
            print("you have not made any bookings yet!")
            return

        tickets_num = len(self.booked_seats)
        tickets_cost = tickets_num * self.ticket_price
        self.total_payable += tickets_cost
        print(f"payment done successfully, your tickets cost KES {tickets_cost}")


    def finalize_booking(self):
        self.make_payment()
        self.save_booked_seats()
        self.booked_seats.clear()


def start_system():
    system = TicketPayment()

    while True:
        print("\n 1. Create Account\n 2. Login\n 3. Exit")

        choice = input("Enter choice (1-3): ")
        if choice == "1":
            email = input("enter your email: ").strip()
            password = input("enter your password: ").strip()
            system.create_account(email,password)

        elif choice == "2":
            email = input("enter your email: ").strip()
            password = input("enter your password: ").strip()
            system.login(email, password)

            if system.logged_in_user:
                system.booking_seat()
                system.save_users_to_file()

        elif choice == "3":
            print("Goodbye")
            break

        else:
            print("invalid option!")

start_system()











