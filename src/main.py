import tkinter as tk


def main():
    window = tk.Tk()
    window.title("Hospital Shift Planner")
    window.geometry("900x600")

    button_bar = tk.Frame(window)
    button_bar.pack(pady=10)

    for name in ("Start", "Status", "Pause", "Resume", "Restart", "Exit"):
        button = tk.Button(button_bar, text=name, width=10)
        button.pack(side="left", padx=5)

    window.mainloop()


if __name__ == "__main__":
    main()
