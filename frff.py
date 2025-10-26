import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
from tkinter import font as tkFont

# --- قوائم البيانات ---
cash_purchases = []
installment_purchases = []
customers = []

# --- 1. الهوية البصرية: تعريف الألوان والخطوط (اللوحة الجديدة) ---

# لوحة ألوان عصرية (Orange & Dark Blue)
BG_COLOR = "#1f2b3b"       # خلفية رئيسية (أزرق غامق/رمادي)
FRAME_BG = "#2a3647"      # خلفية الإطارات (درجة أفتح قليلاً)
TEXT_COLOR = "#E0E0E0"     # لون النص الأساسي (أبيض باهت)
ACCENT_COLOR = "#fd9908"   # برتقالي جذاب (لون التمييز)
ENTRY_BG = "#2a3647"       # خلفية حقول الإدخال
ENTRY_FG = "#FFFFFF"       # نص حقول الإدخال
BUTTON_BG = ACCENT_COLOR
BUTTON_FG = "#000000"      # نص أسود على الأزرار البرتقالية للتباين
BUTTON_HOVER = "#ffab3a"   # لون الزر عند مرور الماوس (برتقالي أفتح)

# تعريف الخطوط الحديثة (تبقى كما هي)
TITLE_FONT = ("Segoe UI Black", 32, "bold")
SUBTITLE_FONT = ("Segoe UI Light", 14)
LABEL_FONT = ("Segoe UI Semibold", 14)
BASE_FONT = ("Segoe UI", 12)
INVOICE_FONT = ("Consolas", 12) # خط تقني/Monospace للفاتورة

# --- 2. الدوال الأساسية ---

def add_cash_purchase():
    try:
        customer_name = entry_customer_name.get()
        item = entry_item.get()
        price = float(entry_price.get())
        quantity = int(entry_quantity.get())
        details = entry_details.get("1.0", tk.END).strip()
        
        if not customer_name or not item:
            messagebox.showerror("خطأ", "يرجى ملء اسم العميل والمنتج")
            return

        total = price * quantity
        purchase_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        purchase_details = {
            "customer_name": customer_name, "item": item, "price": price,
            "quantity": quantity, "total": total, "date": purchase_date,
            "type": "نقدي", "details": details
        }
        
        cash_purchases.append(purchase_details)
        customers.append(purchase_details)
        messagebox.showinfo("نجاح", "تمت إضافة المشتريات النقدية بنجاح!")
        
        entry_customer_name.delete(0, tk.END)
        entry_item.delete(0, tk.END)
        entry_price.delete(0, tk.END)
        entry_quantity.delete(0, tk.END)
        entry_details.delete("1.0", tk.END)
        
        update_customer_list()
    except ValueError:
        messagebox.showerror("خطأ", "يرجى إدخال قيم صالحة للسعر والكمية")

def add_installment_purchase():
    try:
        customer_name = entry_customer_name_installment.get()
        item = entry_item_installment.get()
        price = float(entry_price_installment.get())
        quantity = int(entry_quantity_installment.get())
        details = entry_details_installment.get("1.0", tk.END).strip()

        if not customer_name or not item:
            messagebox.showerror("خطأ", "يرجى ملء اسم العميل والمنتج")
            return
            
        total = price * quantity
        purchase_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        purchase_details = {
            "customer_name": customer_name, "item": item, "price": price,
            "quantity": quantity, "total": total, "date": purchase_date,
            "type": "تقسيط", "remaining": total, "details": details
        }
        
        installment_purchases.append(purchase_details)
        customers.append(purchase_details)
        messagebox.showinfo("نجاح", "تمت إضافة المشتريات بالتقسيط بنجاح!")
        
        entry_customer_name_installment.delete(0, tk.END)
        entry_item_installment.delete(0, tk.END)
        entry_price_installment.delete(0, tk.END)
        entry_quantity_installment.delete(0, tk.END)
        entry_details_installment.delete("1.0", tk.END)
        
        update_customer_list()
    except ValueError:
        messagebox.showerror("خطأ", "يرجى إدخال قيم صالحة للسعر والكمية")

def pay_installment():
    selected_customer = combo_customer_installment.get()
    
    if not selected_customer:
        messagebox.showerror("خطأ", "يرجى اختيار عميل أولاً")
        return
        
    try:
        amount = float(entry_installment_amount.get())
        
        found = False
        for purchase in installment_purchases:
            if purchase["customer_name"] == selected_customer and purchase["remaining"] > 0:
                if amount <= purchase["remaining"]:
                    purchase["remaining"] -= amount
                    messagebox.showinfo("نجاح", f"تم تسديد القسط بنجاح! المتبقي: {purchase['remaining']:.2f}")
                    found = True
                else:
                    messagebox.showerror("خطأ", "المبلغ المدخل أكبر من المتبقي!")
                entry_installment_amount.delete(0, tk.END)
                if combo_customer.get() == selected_customer:
                    show_customer_details(None)
                break
        
        if not found and selected_customer:
            messagebox.showinfo("ملاحظة", "لا يوجد أقساط متبقية لهذا العميل")
            
    except ValueError:
        messagebox.showerror("خطأ", "يرجى إدخال مبلغ صحيح")

# --- 3. تصميم الفاتورة (تصميم "فاخر" ومحسن) ---
def show_customer_details(event):
    selected_customer = combo_customer.get()
    
    # رأسية الفاتورة (تصميم "سيبراني")
    header = (
        "//=========================================================//\n"
        "//                                                         //\n"
        "//                       OMAR CYBER                        //\n"
        "//            SOLAR & CYBERNETIC SOLUTIONS               //\n"
        "//                                                         //\n"
        "//=========================================================//\n\n"
        f"  CLIENT STATEMENT: {selected_customer}\n"
        f"  DATE ISSUED: {datetime.now().strftime('%Y-%m-%d')}\n"
        "  ---------------------------------------------------------\n\n"
    )
    
    customer_purchases = [p for p in customers if p["customer_name"] == selected_customer]
    
    if not customer_purchases:
        details = "  [No transaction data found for this client]\n"
        text_customer_details.config(state=tk.NORMAL)
        text_customer_details.delete(1.0, tk.END)
        text_customer_details.insert(tk.END, header + details)
        text_customer_details.config(state=tk.DISABLED)
        return

    total_due = 0.0
    body = ""
    
    for purchase in customer_purchases:
        body += f"  > TRANSACTION: {purchase['date']}\n"
        body += f"    {'ITEM:':<12} {purchase['item']}\n"
        body += f"    {'TYPE:':<12} {purchase['type']}\n"
        body += f"    {'QTY:':<12} {purchase['quantity']}\n"
        body += f"    {'PRICE:':<12} ${purchase['price']:.2f}\n"
        body += f"    {'TOTAL:':<12} ${purchase['total']:.2f}\n"
        
        if purchase["type"] == "تقسيط":
            body += f"    {'REMAINING:':<12} ${purchase['remaining']:.2f} [PENDING]\n"
            total_due += purchase['remaining']
            
        if purchase['details'].strip():
            body += f"    {'DETAILS:':<12} {purchase['details']}\n"
        body += "  .........................................................\n\n"

    # تذييل الفاتورة (تصميم جديد)
    footer = (
        "//=========================================================//\n"
        f"     TOTAL OUTSTANDING BALANCE: ${total_due:.2f}\n"
        "//=========================================================//\n\n"
        "         *** THANK YOU FOR YOUR BUSINESS ***\n"
    )
    
    full_invoice = header + body
    if total_due > 0:
        full_invoice += footer
    
    text_customer_details.config(state=tk.NORMAL)
    text_customer_details.delete(1.0, tk.END)
    text_customer_details.insert(tk.END, full_invoice)
    text_customer_details.config(state=tk.DISABLED)

def update_customer_list():
    customer_names = sorted(list(set(p["customer_name"] for p in customers)))
    combo_customer["values"] = customer_names
    combo_customer_installment["values"] = customer_names

# --- 4. إعداد النافذة الرئيسية ---
root = tk.Tk()
root.title("OMAR CYBER - Solar Project Management")
root.geometry("1100x750")
root.configure(bg=BG_COLOR) # استخدام لون الخلفية الجديد
root.resizable(False, False) 

# --- 5. إعداد نمط (Style) احترافي لعناصر TTK ---
# (سيتم تطبيق الألوان الجديدة تلقائياً لأنها معرفة كمتغيرات)
style = ttk.Style()
style.theme_use('clam') 

style.configure("TNotebook", background=BG_COLOR, borderwidth=0)
style.configure("TNotebook.Tab", 
                background=FRAME_BG, 
                foreground=TEXT_COLOR, 
                padding=[15, 8], 
                font=LABEL_FONT,
                borderwidth=0)
style.map("TNotebook.Tab", 
          background=[("selected", ACCENT_COLOR)], # برتقالي عند الاختيار
          foreground=[("selected", BUTTON_FG)])

style.configure("TFrame", background=FRAME_BG)
style.configure("Root.TFrame", background=BG_COLOR) 

style.configure("TLabel", background=FRAME_BG, foreground=TEXT_COLOR, font=LABEL_FONT, padding=5)
style.configure("Header.TLabel", background=BG_COLOR, foreground=ACCENT_COLOR) # عنوان برتقالي
style.configure("Sub.TLabel", background=BG_COLOR, foreground=TEXT_COLOR)

style.configure("TButton", 
                background=BUTTON_BG, # برتقالي
                foreground=BUTTON_FG, # أسود
                font=LABEL_FONT, 
                padding=(20, 10), 
                borderwidth=0,
                relief="flat")
style.map("TButton", 
          background=[("active", BUTTON_HOVER), ("hover", BUTTON_HOVER)], # برتقالي أفتح
          relief=[("hover", "flat")])

style.configure("TEntry", 
                fieldbackground=ENTRY_BG, 
                foreground=ENTRY_FG, 
                font=BASE_FONT, 
                borderwidth=0,
                insertcolor=ACCENT_COLOR, # مؤشر برتقالي
                padding=8)

style.configure("TCombobox", 
                fieldbackground=ENTRY_BG, 
                background=ENTRY_BG, 
                foreground=ENTRY_FG, 
                arrowcolor=ACCENT_COLOR, # سهم برتقالي
                insertcolor=ACCENT_COLOR,
                font=BASE_FONT,
                padding=8)
style.map('TCombobox', 
          fieldbackground=[('readonly', ENTRY_BG)], 
          foreground=[('readonly', ENTRY_FG)])

style.configure("TSeparator", background=ENTRY_BG)


# --- 6. رأس الصفحة (هوية الشركة) ---
header_frame = ttk.Frame(root, style="Root.TFrame")
header_frame.pack(pady=(30, 15)) 

header_label = ttk.Label(header_frame, text="OMAR CYBER", font=TITLE_FONT, style="Header.TLabel")
header_label.pack()

subtitle_label = ttk.Label(header_frame, text="لإدارة مشاريع الطاقة والحلول التقنية", font=SUBTITLE_FONT, style="Sub.TLabel")
subtitle_label.pack()


# --- 7. إعداد التبويبات (Notebook) ---
tab_control = ttk.Notebook(root)
tab_control.pack(expand=1, fill="both", padx=30, pady=15)

tab_cash = ttk.Frame(tab_control, style="TFrame")
tab_installment = ttk.Frame(tab_control, style="TFrame")
tab_customers = ttk.Frame(tab_control, style="TFrame")

tab_control.add(tab_cash, text="  نقدي  ")
tab_control.add(tab_installment, text="  تقسيط  ")
tab_control.add(tab_customers, text="  العملاء  ")

# --- دالة مساعدة لإنشاء واجهة نظيفة (الكود المصحح) ---
def create_form_row(parent, label_text, row):
    label = ttk.Label(parent, text=label_text)
    label.grid(row=row, column=0, padx=10, pady=10, sticky="w")
    
    if label_text == "التفاصيل:":
        text_frame = tk.Frame(parent, bg=ENTRY_BG, bd=1, relief="solid")
        
        entry = tk.Text(text_frame, height=5, width=40, font=BASE_FONT, bg=ENTRY_BG, 
                        fg=ENTRY_FG, insertbackground=ACCENT_COLOR, relief="flat",
                        borderwidth=0, wrap="word", undo=True)
        
        entry.pack(padx=1, pady=1)
        
        text_frame.grid(row=row, column=1, padx=10, pady=10, sticky="ew")
        return entry
    else:
        entry = ttk.Entry(parent, width=40)
        entry.grid(row=row, column=1, padx=10, pady=10, sticky="ew")
        return entry

# --- 8. تبويب: المشتريات النقدية (تصميم جديد) ---
cash_frame = ttk.Frame(tab_cash, padding=50) 
cash_frame.pack(expand=True, fill="both")
cash_frame.columnconfigure(1, weight=1)

entry_customer_name = create_form_row(cash_frame, "اسم العميل:", 0)
entry_item = create_form_row(cash_frame, "المنتج:", 1)
entry_price = create_form_row(cash_frame, "السعر:", 2)
entry_quantity = create_form_row(cash_frame, "الكمية:", 3)
entry_details = create_form_row(cash_frame, "التفاصيل:", 4)

button_add_cash = ttk.Button(cash_frame, text="إضافة عملية نقدية", command=add_cash_purchase)
button_add_cash.grid(row=5, column=0, columnspan=2, padx=10, pady=40, sticky="ew")

# --- 9. تبويب: المشتريات بالتقسيط (تصميم جديد) ---
inst_frame = ttk.Frame(tab_installment, padding=50) 
inst_frame.pack(expand=True, fill="both")
inst_frame.columnconfigure(1, weight=1)

entry_customer_name_installment = create_form_row(inst_frame, "اسم العميل:", 0)
entry_item_installment = create_form_row(inst_frame, "المنتج:", 1)
entry_price_installment = create_form_row(inst_frame, "السعر:", 2)
entry_quantity_installment = create_form_row(inst_frame, "الكمية:", 3)
entry_details_installment = create_form_row(inst_frame, "التفاصيل:", 4)

button_add_installment = ttk.Button(inst_frame, text="إضافة عملية تقسيط", command=add_installment_purchase)
button_add_installment.grid(row=5, column=0, columnspan=2, padx=10, pady=30, sticky="ew")

separator = ttk.Separator(inst_frame, orient='horizontal')
separator.grid(row=6, column=0, columnspan=2, sticky='ew', pady=15, padx=10)

ttk.Label(inst_frame, text="اختر العميل:").grid(row=7, column=0, padx=10, pady=10, sticky="w")
combo_customer_installment = ttk.Combobox(inst_frame, font=BASE_FONT, state="readonly")
combo_customer_installment.grid(row=7, column=1, padx=10, pady=10, sticky="ew")

ttk.Label(inst_frame, text="المبلغ المدفوع:").grid(row=8, column=0, padx=10, pady=10, sticky="w")
entry_installment_amount = ttk.Entry(inst_frame)
entry_installment_amount.grid(row=8, column=1, padx=10, pady=10, sticky="ew")

button_pay_installment = ttk.Button(inst_frame, text="تسديد قسط", command=pay_installment)
button_pay_installment.grid(row=9, column=0, columnspan=2, padx=10, pady=30, sticky="ew")

# --- 10. تبويب: العملاء (تصميم الفاتورة) ---
cust_frame = ttk.Frame(tab_customers, padding=30)
cust_frame.pack(expand=True, fill="both")
cust_frame.columnconfigure(0, weight=1) 
cust_frame.rowconfigure(1, weight=1)    

cust_select_frame = ttk.Frame(cust_frame)
cust_select_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
cust_select_frame.columnconfigure(1, weight=1)

ttk.Label(cust_select_frame, text="اختر العميل لعرض الفاتورة:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
combo_customer = ttk.Combobox(cust_select_frame, font=BASE_FONT, state="readonly")
combo_customer.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
combo_customer.bind("<<ComboboxSelected>>", show_customer_details)

# خانة عرض الفاتورة (ستستخدم الألوان الجديدة تلقائياً)
text_customer_details = tk.Text(cust_frame, font=INVOICE_FONT, 
                                bg=BG_COLOR, # خلفية زرقاء داكنة
                                fg=ACCENT_COLOR, # نص برتقالي فاقع
                                relief="flat", 
                                borderwidth=1, 
                                highlightbackground=FRAME_BG, 
                                state=tk.DISABLED,
                                wrap="word",
                                undo=True)
text_customer_details.grid(row=1, column=0, sticky="nsew")

# --- 11. بدء التشغيل ---
update_customer_list()
root.mainloop()