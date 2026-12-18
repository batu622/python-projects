import tkinter as tk
def selam_ver():
         print("Butona basıldı")
pencere = tk.Tk()
buton=tk.Button(pencere,text="Bana tıkla", bg="blue",fg="white", command=selam_ver)
buton.pack()
pencere.mainloop()
