from datetime import datetime

def fmt_clock(dt):
    """Format a datetime as HH:MM:SS (or '-' if not set)."""
    return dt.strftime("%H:%M:%S") if dt else "-"


def fmt_duration(seconds):
    """Format seconds as MM:SS (or HH:MM:SS if over an hour)."""
    if seconds is None:
        return "-"
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

class Customer:
    def __init__(self, number, name, service="", arrival_time=None):
        self.number = number                              
        self.name = name
        self.service = service
        self.arrival_time = arrival_time or datetime.now()  
        self.start_time = None                            
        self.end_time = None                              
        self.server = None                                

    @property
    def waiting_time(self):
        """Seconds between arrival and start of service."""
        if self.start_time is None:
            return None
        return (self.start_time - self.arrival_time).total_seconds()

    @property
    def service_time(self):
        """Seconds between start and end of service."""
        if self.start_time is None or self.end_time is None:
            return None
        return (self.end_time - self.start_time).total_seconds()

    def __str__(self):
        label = f"#{self.number} {self.name}"
        if self.service:
            label += f" ({self.service})"
        return label



class Node:
    def __init__(self, data=None):
        self.data = data
        self.next = None


class Queue:
    def __init__(self):
        self.front = None
        self.rear = None
        self._size = 0

    def is_empty(self):
        return self.front is None

    def enqueue(self, data):
        new_node = Node(data)
        if self.rear is None:
            self.front = self.rear = new_node
        else:
            self.rear.next = new_node
            self.rear = new_node
        self._size += 1

    def dequeue(self):
        if self.is_empty():
            return None
        temp = self.front
        self.front = temp.next
        if self.front is None:
            self.rear = None
        self._size -= 1
        return temp.data

    def peek(self):
        if self.is_empty():
            return None
        return self.front.data

    def get_all(self):
        items = []
        current = self.front
        while current:
            items.append(current.data)
            current = current.next
        return items

    def size(self):
        return self._size

    def clear(self):
        self.front = self.rear = None
        self._size = 0



class Server:
    """
    Idle time = time the server is free (not serving anyone).
    It starts counting when the system opens and after every service
    ends, and stops when the next service begins.
    """

    def __init__(self, name="Server"):
        self.name = name
        self.reset()

    def reset(self):
        self.idle_time = 0.0                  
        self.free_since = datetime.now()      
        self.current = None                  

    def is_busy(self):
        return self.current is not None

    def start_service(self, customer, now=None):
        now = now or datetime.now()
        self.idle_time += (now - self.free_since).total_seconds()
        self.free_since = None
        customer.start_time = now
        customer.server = self.name
        self.current = customer

    def end_service(self, now=None):
        if self.current is None:
            return None
        now = now or datetime.now()
        customer = self.current
        customer.end_time = now
        self.current = None
        self.free_since = now
        return customer

    def total_idle(self, now=None):
        """Idle time so far, including the current idle stretch."""
        now = now or datetime.now()
        if self.free_since is not None:
            return self.idle_time + (now - self.free_since).total_seconds()
        return self.idle_time


def show_menu():
    print("\nQueue Operations:")
    print("1. Add Customer (arrival)")
    print("2. Start Service (choose seat 1 or 2)")
    print("3. End Service (choose seat 1 or 2)")
    print("4. Peek (See Next Customer)")
    print("5. View Queue + seat status")
    print("6. Report (all served customers + idle time of each seat)")
    print("7. Clear Queue")
    print("8. Exit")


def ask_server(servers):
    pick = input(f"Which seat (1-{len(servers)})? ").strip()
    if pick.isdigit() and 1 <= int(pick) <= len(servers):
        return servers[int(pick) - 1]
    print("Invalid seat.")
    return None


def print_report(records, servers):
    if not records:
        print("No customers served yet.")
    else:
        header = (f"{'No':<4}{'Name':<12}{'Seat':<10}{'Arrival':<10}{'Start':<10}"
                  f"{'End':<10}{'Service':<9}{'Wait':<9}")
        print("\n" + header)
        print("-" * len(header))
        for c in records:
            print(f"{c.number:<4}{c.name[:10]:<12}{c.server:<10}{fmt_clock(c.arrival_time):<10}"
                  f"{fmt_clock(c.start_time):<10}{fmt_clock(c.end_time):<10}"
                  f"{fmt_duration(c.service_time):<9}{fmt_duration(c.waiting_time):<9}")
    print()
    for sv in servers:
        print(f"{sv.name} idle time: {fmt_duration(sv.total_idle())}")


def main():
    queue = Queue()
    servers = [Server("Seat 1"), Server("Seat 2")]
    records = []
    counter = 0

    while True:
        show_menu()
        choice = input("\nEnter your choice: ").strip()

        if choice == '1':
            name = input("Enter customer name: ").strip()
            if not name:
                print("Name cannot be empty.")
                continue
            service = input("Enter service type: ").strip()
            counter += 1
            c = Customer(counter, name, service)
            queue.enqueue(c)
            print(f"{c} added at {fmt_clock(c.arrival_time)}.")
        elif choice == '2':
            sv = ask_server(servers)
            if sv is None:
                continue
            if sv.is_busy():
                print(f"{sv.name} is busy with {sv.current}. End that service first.")
            elif queue.is_empty():
                print("Queue is empty, no customer to serve.")
            else:
                c = queue.dequeue()
                sv.start_service(c)
                print(f"{sv.name} started {c} at {fmt_clock(c.start_time)} "
                      f"(waited {fmt_duration(c.waiting_time)}).")
        elif choice == '3':
            sv = ask_server(servers)
            if sv is None:
                continue
            c = sv.end_service()
            if c:
                records.append(c)
                print(f"{sv.name} finished {c} at {fmt_clock(c.end_time)} "
                      f"(service time {fmt_duration(c.service_time)}).")
            else:
                print(f"{sv.name} has no service in progress.")
        elif choice == '4':
            nxt = queue.peek()
            print(f"Next customer: {nxt}" if nxt else "Queue is empty.")
        elif choice == '5':
            for sv in servers:
                print(f"{sv.name}: {'serving ' + str(sv.current) if sv.is_busy() else 'idle'}")
            items = queue.get_all()
            if items:
                for c in items:
                    print(f"  waiting: {c} - arrived {fmt_clock(c.arrival_time)}")
            else:
                print("Queue is empty.")
        elif choice == '6':
            print_report(records, servers)
        elif choice == '7':
            queue.clear()
            print("Queue cleared.")
        elif choice == '8':
            print("Exiting the program.")
            break
        else:
            print("Invalid choice, please try again.")


if __name__ == "__main__":
    main()
