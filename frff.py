import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta
import json
import os
import csv
from calendar import monthrange 

# *** يُرجى تثبيت ReportLab باستخدام الأمر: pip install reportlab ***
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.units import inch
    PDF_READY = True
except ImportError:
    PDF_READY = False
    print("WARNING: ReportLab not installed. PDF export feature is disabled.")

# --- 0. حفظ وتحميل البيانات ---
DATA_FILE = "sales_data.json"

# --- قوائم البيانات ---
invoices = [] 
installment_payments = [] 
known_items = set() 

# ثابت مالي للتعامل مع أخطاء الفاصلة العائمة
EPSILON = 0.01 

# --- دوال حفظ وتحميل البيانات (لا تغيير) ---
def load_data():
    """تحميل جميع بيانات المبيعات والأقساط والدفعات من ملف JSON."""
    global invoices, installment_payments, known_items
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                invoices = data.get('invoices', [])
                installment_payments = data.get('installment_payments', [])
            
            known_items.update(inv.get('item') for inv in invoices if inv.get('item'))
            
            print(f"بيانات تم تحميلها بنجاح من {DATA_FILE}")
        except Exception as e:
            messagebox.showerror("خطأ في التحميل", f"حدث خطأ أثناء تحميل البيانات: {e}")
            invoices = []
            installment_payments = []
    else:
        print("ملف البيانات غير موجود. البدء ببيانات فارغة.")

def save_data():
    """حفظ جميع البيانات الحالية إلى ملف JSON."""
    data = {
        'invoices': invoices,
        'installment_payments': installment_payments
    }
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"بيانات تم حفظها بنجاح إلى {DATA_FILE}")
    except Exception as e:
        messagebox.showerror("خطأ في الحفظ", f"حدث خطأ أثناء حفظ البيانات: {e}")

# --- 1. الهوية البصرية (تصميم احترافي) ---

BG_COLOR = "#0D1117"        # أسود GitHub
FRAME_BG = "#161B22"        
TEXT_COLOR = "#C9D1D9"      
ACCENT_COLOR = "#0C8EFF"    # أزرق حاد
ENTRY_BG = "#21262D"        
ENTRY_FG = "#FFFFFF"        
BUTTON_BG = ACCENT_COLOR
BUTTON_FG = "#FFFFFF"       
BUTTON_HOVER = "#24A3FF"    
ERROR_COLOR = "#FF6347"     
SUCCESS_COLOR = "#3FB950"   
PROFIT_COLOR = "#FFD700"    
ALERT_DUE_SOON = "#FFA500"  
VALID_COLOR = SUCCESS_COLOR 
INVALID_COLOR = ERROR_COLOR 

# تعريف الخطوط الحديثة
TITLE_FONT = ("Segoe UI Black", 32, "bold")
SUBTITLE_FONT = ("Segoe UI Light", 14)
LABEL_FONT = ("Segoe UI Semibold", 14)
BASE_FONT = ("Segoe UI", 12)
INVOICE_FONT = ("Consolas", 12) 
DASHBOARD_FONT = ("Segoe UI Semibold", 18)


# --- 2. الدوال الأساسية والمساعدة ---

def get_next_invoice_id():
    """يحسب رقم الفاتورة التالي."""
    if not invoices:
        return 1
    return max(inv['id'] for inv in invoices) + 1

def update_known_items(item_name):
    """يضيف منتج جديد إلى قائمة المنتجات المعروفة."""
    if item_name and item_name not in known_items:
        known_items.add(item_name)

def get_invoice_balance(invoice_id):
    """تحسب المبلغ المتبقي على فاتورة معينة بالتقسيط."""
    invoice = next((inv for inv in invoices if inv["id"] == invoice_id), None)
    if not invoice or invoice["type"] != "تقسيط":
        return 0.0, 0.0 # (paid, remaining)
    
    paid_amount = sum(p['amount'] for p in installment_payments if p['invoice_id'] == invoice_id)
    remaining = invoice["total"] - paid_amount
    return paid_amount, remaining

def get_date_range(period):
    """تحديد نطاق التاريخ بناءً على الفلتر المختار."""
    today = datetime.now().date()
    
    if period == "اليوم":
        start_date = today
        end_date = today
    elif period == "الأسبوع الحالي":
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
    elif period == "الشهر الحالي":
        start_date = today.replace(day=1)
        _, days_in_month = monthrange(today.year, today.month)
        end_date = today.replace(day=days_in_month)
    elif period == "العام الحالي":
        start_date = today.replace(month=1, day=1)
        end_date = today.replace(month=12, day=31)
    else: 
        start_date = datetime.min.date()
        end_date = datetime.max.date()
        
    return start_date, end_date

# --- 3. الدوال التفاعلية للواجهة (مع ميزة التحقق البصري) ---

def validate_numeric_input(var, entry, min_val=0):
    """تطبيق التحقق البصري على حقول الإدخال الرقمية."""
    try:
        value = var.get()
        if isinstance(entry, (ttk.Entry, ttk.Combobox)):
            if value >= min_val:
                entry.config(highlightbackground=VALID_COLOR)
                return True
            else:
                entry.config(highlightbackground=INVALID_COLOR)
                return False
        return True 
    except tk.TclError:
        if isinstance(entry, (ttk.Entry, ttk.Combobox)):
            entry.config(highlightbackground=INVALID_COLOR)
        return False

def setup_validation(entry, var, min_val=0):
    """يربط متغير tkinter بوظيفة التحقق عند تغيير القيمة."""
    def callback(*args):
        validate_numeric_input(var, entry, min_val)
        
    var.trace_add("write", callback)
    entry.after(100, lambda: validate_numeric_input(var, entry, min_val))


# --- 4. إدارة عمليات الشراء (نقدي) ---

def add_cash_purchase():
    if not (validate_numeric_input(price_var_cash, entry_price) and 
            validate_numeric_input(quantity_var_cash, entry_quantity, min_val=1) and
            validate_numeric_input(cost_var_cash, entry_cost)):
        messagebox.showerror("خطأ", "يرجى تصحيح القيم المدخلة (السعر، الكمية، التكلفة).")
        return
    
    try:
        customer_name = entry_customer_name.get().strip()
        item = entry_item.get().strip()
        price = price_var_cash.get()
        quantity = quantity_var_cash.get()
        cost = cost_var_cash.get() 
        details = entry_details.get("1.0", tk.END).strip()
        
        if not customer_name or not item:
            messagebox.showerror("خطأ", "يرجى ملء اسم العميل والمنتج")
            return

        total = price * quantity
        profit = total - (cost * quantity)
        invoice_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        invoice_details = {
            "id": get_next_invoice_id(), 
            "customer_name": customer_name, 
            "item": item, 
            "price": price,
            "cost": cost,        
            "quantity": quantity, 
            "total": total, 
            "profit": profit,    
            "date": invoice_date,
            "type": "نقدي", 
            "status": "مُسدد", 
            "details": details
        }
        
        invoices.append(invoice_details)
        update_known_items(item)
        save_data() 
        messagebox.showinfo("نجاح", f"تمت إضافة الفاتورة النقدية رقم {invoice_details['id']} بنجاح!\nالربح: ${profit:,.2f}")
        
        # مسح حقول الإدخال
        entry_customer_name.delete(0, tk.END)
        entry_item.delete(0, tk.END)
        price_var_cash.set(0.0)
        cost_var_cash.set(0.0) 
        quantity_var_cash.set(1)
        entry_details.delete("1.0", tk.END)
        
        entry_price.config(highlightbackground=ENTRY_BG)
        entry_cost.config(highlightbackground=ENTRY_BG)
        entry_quantity.config(highlightbackground=ENTRY_BG)

        update_customer_list()
        update_dashboard()

    except Exception as e:
        messagebox.showerror("خطأ", f"حدث خطأ غير متوقع: {e}")

# --- 5. إدارة عمليات الشراء (تقسيط) ---

def add_installment_purchase():
    if not (validate_numeric_input(price_var_installment, entry_price_installment) and 
            validate_numeric_input(quantity_var_installment, entry_quantity_installment, min_val=1) and
            validate_numeric_input(cost_var_installment, entry_cost_installment) and
            validate_numeric_input(down_payment_var, entry_down_payment) and
            validate_numeric_input(num_installments_var, entry_num_installments, min_val=0)):
        messagebox.showerror("خطأ", "يرجى تصحيح القيم المدخلة (السعر، الكمية، التكلفة، الدفعة المقدمة، عدد الأقساط).")
        return

    try:
        customer_name = entry_customer_name_installment.get().strip()
        item = entry_item_installment.get().strip()
        price = price_var_installment.get()
        quantity = quantity_var_installment.get()
        cost = cost_var_installment.get() 
        details = entry_details_installment.get("1.0", tk.END).strip()

        down_payment = down_payment_var.get()
        num_installments = num_installments_var.get()
        interval = combo_interval.get().strip()
        
        if not customer_name or not item or not interval:
            messagebox.showerror("خطأ", "يرجى ملء اسم العميل والمنتج وتحديد فترة التكرار.")
            return

        total = price * quantity
        if down_payment > total + EPSILON:
             messagebox.showerror("خطأ", "الدفعة الأولى أكبر من الإجمالي الكلي.")
             return
             
        profit = total - (cost * quantity) 
        invoice_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # تحديد تاريخ الاستحقاق (هنا نستخدم تاريخ القسط الأول)
        due_date_str = "مُسدد"
        current_date = datetime.now()
        
        if num_installments > 0 and (total - down_payment > EPSILON):
            if interval == "شهري":
                due_date_str = (current_date + timedelta(days=30)).strftime("%Y-%m-%d")
            elif interval == "ربع سنوي":
                due_date_str = (current_date + timedelta(days=90)).strftime("%Y-%m-%d")
            elif interval == "سنوي":
                due_date_str = (current_date.replace(year=current_date.year + 1)).strftime("%Y-%m-%d")

        
        invoice_details = {
            "id": get_next_invoice_id(), 
            "customer_name": customer_name, 
            "item": item, 
            "price": price,
            "cost": cost,        
            "quantity": quantity, 
            "total": total, 
            "profit": profit,    
            "date": invoice_date,
            "down_payment": down_payment,       
            "num_installments": num_installments, 
            "interval": interval,               
            "due_date": due_date_str, 
            "type": "تقسيط", 
            "status": "مُسدد" if total <= down_payment + EPSILON else "قسط غير مدفوع", 
            "details": details,
        }
        
        invoices.append(invoice_details)
        update_known_items(item)
        save_data() 
        messagebox.showinfo("نجاح", f"تمت إضافة فاتورة التقسيط رقم {invoice_details['id']} بنجاح!\nالإجمالي: ${total:,.2f}\nالدفعة المقدمة: ${down_payment:,.2f}")
        
        # مسح حقول الإدخال
        entry_customer_name_installment.delete(0, tk.END)
        entry_item_installment.delete(0, tk.END)
        price_var_installment.set(0.0)
        cost_var_installment.set(0.0) 
        quantity_var_installment.set(1)
        down_payment_var.set(0.0) 
        num_installments_var.set(1)
        entry_details_installment.delete("1.0", tk.END)
        
        entry_price_installment.config(highlightbackground=ENTRY_BG)
        entry_cost_installment.config(highlightbackground=ENTRY_BG)
        entry_quantity_installment.config(highlightbackground=ENTRY_BG)
        entry_down_payment.config(highlightbackground=ENTRY_BG)
        entry_num_installments.config(highlightbackground=ENTRY_BG)
        
        update_customer_list()
        update_dashboard()
    except Exception as e:
        messagebox.showerror("خطأ", f"حدث خطأ غير متوقع: {e}")


def pay_installment():
    selected_invoice_str = combo_invoice_installment.get()
    
    if "لا توجد أقساط" in selected_invoice_str or not selected_invoice_str:
        messagebox.showerror("خطأ", "يرجى اختيار فاتورة تقسيط مستحقة أولاً")
        return
        
    try:
        invoice_id_str = selected_invoice_str.split('#')[1].split(' ')[0]
        invoice_id = int(invoice_id_str)
        amount = float(entry_installment_amount.get())
        
        if amount <= 0:
            messagebox.showerror("خطأ", "يجب أن يكون المبلغ أكبر من صفر")
            return
        
        invoice = next((inv for inv in invoices if inv["id"] == invoice_id), None)
        
        if invoice and invoice["type"] == "تقسيط":
            paid_amount, remaining = get_invoice_balance(invoice_id)
            
            if remaining < EPSILON:
                messagebox.showinfo("ملاحظة", f"الفاتورة رقم #{invoice_id} مُسددة بالكامل.")
                return

            if amount > remaining + EPSILON:
                messagebox.showerror("خطأ", f"المبلغ المدخل (${amount:,.2f}) أكبر من المتبقي (${remaining:,.2f})!")
                return
            
            # تسجيل الدفعة
            payment_details = {
                "invoice_id": invoice_id,
                "amount": amount,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            installment_payments.append(payment_details)
            
            # تحديث حالة الفاتورة
            new_remaining = remaining - amount
            if new_remaining < EPSILON: 
                invoice["status"] = "مُسدد"
                new_remaining = 0.0
            else:
                invoice["status"] = "قسط غير مدفوع"
            
            save_data() 
            messagebox.showinfo("نجاح", f"تم تسديد قسط مبلغ ${amount:,.2f} للفاتورة رقم #{invoice_id}.\nالمتبقي: ${new_remaining:,.2f}")
            
            entry_installment_amount.delete(0, tk.END)
            update_customer_list()
            update_dashboard()
            if combo_customer.get() == invoice["customer_name"]:
                show_customer_details(None)
                
        else:
            messagebox.showerror("خطأ", "لم يتم العثور على فاتورة تقسيط بهذا الرقم.")
            
    except ValueError:
        messagebox.showerror("خطأ", "يرجى إدخال مبلغ صحيح")
    except IndexError:
        messagebox.showerror("خطأ", "صيغة اختيار الفاتورة غير صحيحة.")

def navigate_to_payment():
    """ينتقل إلى تبويب التقسيط ويحاول تعبئة حقل اختيار الفاتورة."""
    selected_customer = combo_customer.get()
    
    if not selected_customer:
        messagebox.showwarning("تنبيه", "يرجى اختيار عميل أولاً لعرض أقساطه المستحقة.")
        return

    tab_control.select(2) 
    
    due_invoices_for_customer = [
        inv_str for inv_str in combo_invoice_installment["values"]
        if selected_customer in inv_str
    ]
    
    if due_invoices_for_customer:
        combo_invoice_installment.set(due_invoices_for_customer[0])
        entry_installment_amount.focus_set()
    else:
        messagebox.showinfo("تنبيه", f"لا توجد أقساط مستحقة حالياً للعميل: {selected_customer}")
        combo_invoice_installment.set("لا توجد أقساط مستحقة")

def print_customer_statement():
    """يجمع بيانات كشف حساب العميل الحالي ويستدعي دالة التصدير PDF."""
    selected_customer = combo_customer.get()
    if not selected_customer:
        messagebox.showwarning("تنبيه", "يرجى اختيار عميل لطباعة كشف حسابه.")
        return

    customer_invoices = [inv for inv in invoices if inv["customer_name"] == selected_customer]
    
    if not customer_invoices:
        messagebox.showinfo("تنبيه", "لا توجد معاملات للعميل المختار لطباعتها.")
        return

    # استدعاء دالة توليد PDF
    export_invoice_pdf(customer_invoices, selected_customer)

def export_invoice_pdf(customer_invoices, selected_customer):
    """
    تنشئ ملف PDF حقيقي لكشف حساب العميل باستخدام ReportLab.
    """
    if not PDF_READY:
        messagebox.showerror("خطأ في التصدير", "مكتبة ReportLab غير مثبتة. يرجى تثبيتها باستخدام 'pip install reportlab'.")
        return
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{selected_customer}_Statement_{timestamp}.pdf"
    
    try:
        # إعداد ملف PDF
        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []
        
        # 1. العنوان والهوية
        elements.append(Paragraph("<b>OMAR CYBER - CLIENT STATEMENT</b>", styles['Heading1']))
        elements.append(Paragraph("SOLAR & CYBERNETIC SOLUTIONS", styles['Normal']))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"<b>Client: {selected_customer}</b>", styles['Heading2']))
        elements.append(Paragraph(f"Date Issued: {datetime.now().strftime('%Y-%m-%d')}", styles['Normal']))
        elements.append(Spacer(1, 12))
        
        total_due = 0.0
        
        # 2. جدول البيانات
        data = [
            ["ID", "Item/Details", "Total ($)", "Paid ($)", "Remaining ($)", "Status"]
        ]
        
        for inv in customer_invoices:
            if inv['type'] == 'نقدي':
                data.append([
                    inv['id'],
                    inv['item'],
                    f"${inv['total']:,.2f}",
                    f"${inv['total']:,.2f}",
                    "$0.00",
                    inv['status']
                ])
            else:
                paid, remaining = get_invoice_balance(inv['id'])
                total_due += remaining
                
                status_color = colors.red if remaining > EPSILON else colors.green
                
                data.append([
                    inv['id'],
                    f"{inv['item']} (Next Due: {inv.get('due_date', 'N/A')})",
                    f"${inv['total']:,.2f}",
                    f"${paid:,.2f}",
                    f"${remaining:,.2f}",
                    Paragraph(inv['status'], ParagraphStyle(name='StatusStyle', textColor=status_color))
                ])

        # 3. بناء الجدول وتنسيقه
        table = Table(data, colWidths=[0.5*inch, 2.5*inch, 1*inch, 1*inch, 1.2*inch, 0.8*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'), # محاذاة النص لليسار
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 24))
        
        # 4. الرصيد الإجمالي المستحق
        elements.append(Paragraph(f"<b>TOTAL OUTSTANDING BALANCE: ${total_due:,.2f}</b>", styles['Heading3']))

        doc.build(elements)
        messagebox.showinfo("نجاح", f"تم تصدير كشف حساب العميل إلى ملف PDF:\n{filename}")

    except Exception as e:
        messagebox.showerror("خطأ في PDF", f"حدث خطأ أثناء توليد ملف PDF: {e}")

def show_customer_details(event):
    selected_customer = combo_customer.get()
    
    header = (
        f"\n//=========================================================//\n"
        f"//                     OMAR CYBER                          //\n"
        f"//               SOLAR & CYBERNETIC SOLUTIONS                //\n"
        f"//=========================================================//\n\n"
        f"   CLIENT STATEMENT: {selected_customer}\n"
        f"   DATE ISSUED: {datetime.now().strftime('%Y-%m-%d')}\n"
        f"   ---------------------------------------------------------\n\n"
    )
    
    customer_invoices = sorted([inv for inv in invoices if inv["customer_name"] == selected_customer], 
                               key=lambda x: x['date'])
    
    text_customer_details.config(state=tk.NORMAL)
    text_customer_details.delete(1.0, tk.END)
    text_customer_details.insert(tk.END, header)
    
    if not customer_invoices:
        details = "   [No transaction data found for this client]\n"
        text_customer_details.insert(tk.END, details)
        text_customer_details.config(state=tk.DISABLED)
        return

    total_due = 0.0
    
    for inv in customer_invoices:
        text_customer_details.insert(tk.END, f"   > INVOICE #{inv['id']} | DATE: {inv['date'].split(' ')[0]} | STATUS: ", "tag_invoice_start")
        
        if inv['status'] == 'مُسدد':
            text_customer_details.insert(tk.END, f"{inv['status']}\n", "tag_green")
        else:
            text_customer_details.insert(tk.END, f"{inv['status']}\n", "tag_orange")
            
        body_part = f"     {'ITEM:':<12} {inv['item']}\n"
        body_part += f"     {'TYPE:':<12} {inv['type']}\n"
        body_part += f"     {'QTY:':<12} {inv['quantity']}\n"
        body_part += f"     {'UNIT PRICE:':<12} ${inv['price']:,.2f}\n"
        body_part += f"     {'UNIT COST:':<12} ${inv.get('cost', 0.0):,.2f}\n" 
        body_part += f"     {'TOTAL:':<12} ${inv['total']:,.2f}\n"
        text_customer_details.insert(tk.END, body_part, "tag_normal")

        text_customer_details.insert(tk.END, f"     {'GROSS PROFIT:':<12} ${inv.get('profit', 0.0):,.2f}\n", "tag_profit_text") 
        
        if inv["type"] == "تقسيط":
            paid, remaining = get_invoice_balance(inv["id"])
            
            text_customer_details.insert(tk.END, f"     {'D. PAYMENT:':<12} ${inv.get('down_payment', 0.0):,.2f}\n", "tag_normal")
            text_customer_details.insert(tk.END, f"     {'SCHEDULE:':<12} {inv.get('num_installments', 'N/A')} @ {inv.get('interval', 'N/A')}\n", "tag_normal") 
            text_customer_details.insert(tk.END, f"     {'NEXT DUE:':<12} {inv.get('due_date', 'N/A')}\n", "tag_normal")
            text_customer_details.insert(tk.END, f"     {'PAID:':<12} ${paid:,.2f}\n", "tag_normal")
            text_customer_details.insert(tk.END, f"     {'REMAINING:':<12} ${remaining:,.2f} [PENDING]\n", "tag_error" if remaining > EPSILON else "tag_normal")
            
            if remaining > EPSILON:
                total_due += remaining
            
            payments = [p for p in installment_payments if p['invoice_id'] == inv['id']]
            if payments:
                text_customer_details.insert(tk.END, f"     {'PAYMENTS LOG:':<12}\n", "tag_normal")
                for i, p in enumerate(payments):
                    text_customer_details.insert(tk.END, f"         - {i+1}: ${p['amount']:,.2f} on {p['date'].split(' ')[0]}\n", "tag_normal")
            
        if inv['details'].strip():
            details_formatted = "\n        ".join(inv['details'].splitlines())
            text_customer_details.insert(tk.END, f"     {'DETAILS:':<12}\n        {details_formatted}\n", "tag_normal")
            
        text_customer_details.insert(tk.END, "   .........................................................\n\n", "tag_normal")

    # تذييل الفاتورة
    footer = (
        "//=========================================================//\n"
        f"     TOTAL OUTSTANDING BALANCE: "
    )
    text_customer_details.insert(tk.END, footer, "tag_invoice_start")
    text_customer_details.insert(tk.END, f"${total_due:,.2f}\n", "tag_error" if total_due > EPSILON else "tag_green")
    
    footer2 = (
        "//=========================================================//\n\n"
        "           *** THANK YOU FOR YOUR BUSINESS ***\n"
    )
    text_customer_details.insert(tk.END, footer2, "tag_normal")
    
    text_customer_details.config(state=tk.DISABLED)

def update_customer_list():
    """تحديث قائمة العملاء المستحقة وقائمة العملاء العامة."""
    customer_names = sorted(list(set(inv["customer_name"] for inv in invoices)))
    combo_customer["values"] = customer_names
    show_installment_invoices() 
    
def show_installment_invoices():
    # يعرض فقط فواتير التقسيط التي لا تزال مستحقة
    due_invoices = []
    for inv in invoices:
        if inv["type"] == "تقسيط":
            _, remaining = get_invoice_balance(inv["id"])
            if remaining > EPSILON:
                due_invoices.append(f"#{inv['id']} - {inv['customer_name']} (M: ${remaining:,.2f})")
    
    combo_invoice_installment["values"] = due_invoices
    if due_invoices:
        current_selection = combo_invoice_installment.get()
        if current_selection not in due_invoices:
            combo_invoice_installment.set(due_invoices[0])
    else:
        combo_invoice_installment.set("لا توجد أقساط مستحقة")
        
def export_data_to_csv():
    """تصدير جميع بيانات الفواتير إلى ملف CSV."""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"Sales_Report_{timestamp}.csv"
    
    headers = [
        'ID', 'Customer Name', 'Item', 'Price', 'Cost', 'Quantity', 'Total', 'Profit', 
        'Type', 'Status', 'Date Issued', 'Next Due Date', 'Down Payment', 'Num Installments', 'Interval'
    ]
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            
            for inv in invoices:
                row = {
                    'ID': inv.get('id'),
                    'Customer Name': inv.get('customer_name', ''),
                    'Item': inv.get('item', ''),
                    'Price': inv.get('price', 0.0),
                    'Cost': inv.get('cost', 0.0),
                    'Quantity': inv.get('quantity', 0),
                    'Total': inv.get('total', 0.0),
                    'Profit': inv.get('profit', 0.0),
                    'Type': inv.get('type', ''),
                    'Status': inv.get('status', ''),
                    'Date Issued': inv.get('date', ''),
                    'Next Due Date': inv.get('due_date', ''),
                    'Down Payment': inv.get('down_payment', 0.0),
                    'Num Installments': inv.get('num_installments', 0),
                    'Interval': inv.get('interval', '')
                }
                writer.writerow(row)
                
        messagebox.showinfo("نجاح", f"تم تصدير {len(invoices)} فاتورة بنجاح إلى الملف:\n{filename}")
        
    except Exception as e:
        messagebox.showerror("خطأ في التصدير", f"حدث خطأ أثناء تصدير البيانات: {e}")


def calculate_dashboard_metrics():
    """يحسب جميع مقاييس لوحة التحكم بناءً على الفلاتر المختارة."""
    
    start_date, end_date = get_date_range(current_filter_period.get())
    filter_type = current_filter_type.get()
    
    total_sales_filtered = 0.0
    total_profit_filtered = 0.0
    total_collected_filtered = 0.0
    total_due_filtered = 0.0
    
    overdue_count = 0
    due_soon_count = 0
    due_soon_amount = 0.0
    today = datetime.now().date()
    
    for inv in invoices:
        try:
            inv_date = datetime.strptime(inv['date'].split(' ')[0], "%Y-%m-%d").date()
        except (ValueError, KeyError):
            continue
            
        type_match = (filter_type == "الكل") or (inv['type'] == filter_type)
        date_match = start_date <= inv_date <= end_date
        
        if date_match and type_match:
            total_sales_filtered += inv['total']
            total_profit_filtered += inv.get('profit', 0.0)
            
            if inv['type'] == 'نقدي':
                total_collected_filtered += inv['total']
            else: 
                paid_in_period = sum(p['amount'] for p in installment_payments 
                                     if p['invoice_id'] == inv['id'] and start_date <= datetime.strptime(p['date'].split(' ')[0], "%Y-%m-%d").date() <= end_date)
                total_collected_filtered += paid_in_period
        
        # حساب المديونيات المستحقة والتنبيهات (دائما لكل الأقساط غير المسددة)
        if inv['type'] == "تقسيط":
            paid, remaining = get_invoice_balance(inv["id"])
            if remaining > EPSILON:
                if date_match and type_match:
                    total_due_filtered += remaining

                try:
                    if inv.get('due_date') != 'مُسدد':
                        due_date = datetime.strptime(inv.get('due_date', '9999-12-31'), "%Y-%m-%d").date()
                        days_diff = (due_date - today).days
                        
                        if days_diff < 0:
                            overdue_count += 1
                        elif 0 <= days_diff <= 7:
                            due_soon_count += 1
                            due_soon_amount += remaining
                except ValueError:
                    pass 
            
    customer_count = len(set(inv["customer_name"] for inv in invoices))
    
    return total_sales_filtered, total_profit_filtered, total_collected_filtered, total_due_filtered, \
           overdue_count, due_soon_count, due_soon_amount, customer_count

def update_dashboard():
    
    sales, profit, collected, due, overdue_c, due_soon_c, due_soon_a, cust_c = calculate_dashboard_metrics()
    
    text_dashboard.config(state=tk.NORMAL)
    text_dashboard.delete(1.0, tk.END)
    
    report_text = (
        f"\n//======================= OMAR CYBER REPORT =====================//\n"
        f"//                     الفترة: {current_filter_period.get()}                     //\n"
        f"//=============================================================//\n"
    )
    
    text_dashboard.insert(tk.END, report_text, "tag_dashboard_title")
    
    # 1. لوحة التنبيهات (Alerts Panel)
    text_dashboard.insert(tk.END, f"\n   ⚠️ ASSET RISK & ALERTS:\n", "tag_dashboard_footer")
    
    text_dashboard.insert(tk.END, f"     🛑 OVERDUE INVOICES COUNT: {overdue_c}\n", 
                          "tag_error" if overdue_c > 0 else "tag_normal")
    
    text_dashboard.insert(tk.END, f"     ⏳ DUE SOON (7 DAYS) COUNT: {due_soon_c}\n", 
                          "tag_alert_due_soon" if due_soon_c > 0 else "tag_normal")
    
    text_dashboard.insert(tk.END, f"     💵 DUE SOON AMOUNT: ${due_soon_a:,.2f}\n", 
                          "tag_alert_due_soon" if due_soon_a > EPSILON else "tag_normal")
                          
    text_dashboard.insert(tk.END, f"   -----------------------------------------------------------\n", "tag_dashboard_footer")

    
    # 2. ملخص الأداء المالي
    text_dashboard.insert(tk.END, f"   💰 TOTAL COLLECTED IN PERIOD:           ${collected:,.2f}\n", "tag_dashboard_collected")
    text_dashboard.insert(tk.END, f"   📈 TOTAL SALES VOLUME:                     ${sales:,.2f}\n", "tag_dashboard_sales")
    text_dashboard.insert(tk.END, f"   🏆 TOTAL GROSS PROFIT:                     ${profit:,.2f}\n", "tag_dashboard_profit_total")
    text_dashboard.insert(tk.END, f"   ⏳ TOTAL OUTSTANDING BALANCE (Due):     ${due:,.2f}\n", "tag_dashboard_due")
    
    # تمييز المستحق
    if due > EPSILON:
        text_dashboard.tag_add("tag_due_highlight", "end-2l linestart", "end-2l lineend")
        text_dashboard.tag_config("tag_due_highlight", foreground=ERROR_COLOR)
    
    report_text_footer = (
        f"   -----------------------------------------------------------\n"
        f"   👤 CUSTOMER BASE: {cust_c}\n"
        f"   🧾 TOTAL INVOICES ISSUED: {len(invoices)}\n"
        f"//=============================================================//"
    )
    text_dashboard.insert(tk.END, report_text_footer, "tag_dashboard_footer")
    
    text_dashboard.config(state=tk.DISABLED)


# --- 6. إعداد النافذة الرئيسية ---
root = tk.Tk() 

root.title("OMAR CYBER - نظام إدارة المبيعات والأقساط V5.5")
root.configure(bg=BG_COLOR)
root.state('zoomed') 
root.resizable(True, True) 

# الفلاتر العالمية 
current_filter_period = tk.StringVar(value="الشهر الحالي")
current_filter_type = tk.StringVar(value="الكل")

# --- 6.1 إعداد نمط (Style) احترافي لعناصر TTK ---
style = ttk.Style()
style.theme_use('clam') 
style.configure("TNotebook", background=BG_COLOR, borderwidth=0)
style.configure("TNotebook.Tab", background=FRAME_BG, foreground=TEXT_COLOR, padding=[15, 8], font=LABEL_FONT, borderwidth=0)
style.map("TNotebook.Tab", background=[("selected", ACCENT_COLOR)], foreground=[("selected", BUTTON_FG)])

style.configure("TFrame", background=FRAME_BG)
style.configure("Root.TFrame", background=BG_COLOR) 
style.configure("TLabel", background=FRAME_BG, foreground=TEXT_COLOR, font=LABEL_FONT, padding=5)
style.configure("Header.TLabel", background=BG_COLOR, foreground=ACCENT_COLOR)
style.configure("Sub.TLabel", background=BG_COLOR, foreground=TEXT_COLOR)

style.configure("TButton", 
                background=BUTTON_BG, 
                foreground=BUTTON_FG, 
                font=LABEL_FONT, 
                padding=(20, 10), 
                borderwidth=0, 
                relief="flat")
style.map("TButton", 
          background=[("active", BUTTON_HOVER)], 
          relief=[("pressed", "sunken"), ("active", "flat")])

# إعداد نمط حقول الإدخال مع مؤشر بصري (استخدام Tk highlight)
style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=ENTRY_FG, font=BASE_FONT, borderwidth=1, insertcolor=ACCENT_COLOR, padding=8, highlightthickness=2, relief="flat")
style.map("TEntry", 
          highlightbackground=[("focus", ACCENT_COLOR)], 
          highlightcolor=[("focus", ACCENT_COLOR)])
          
style.configure("TCombobox", fieldbackground=ENTRY_BG, background=ENTRY_BG, foreground=ENTRY_FG, arrowcolor=ACCENT_COLOR, insertcolor=ACCENT_COLOR, font=BASE_FONT, padding=8, highlightthickness=1)
style.map('TCombobox', fieldbackground=[('readonly', ENTRY_BG)], foreground=[('readonly', ENTRY_FG)])
style.configure("TSeparator", background=ENTRY_BG)

# --- 7. رأس الصفحة (هوية الشركة) ---
header_frame = ttk.Frame(root, style="Root.TFrame")
header_frame.pack(pady=(30, 15)) 

header_label = ttk.Label(header_frame, text="OMAR CYBER", font=TITLE_FONT, style="Header.TLabel")
header_label.pack()

subtitle_label = ttk.Label(header_frame, text="نظام إدارة المبيعات والأقساط لمشاريع الطاقة والحلول التقنية", font=SUBTITLE_FONT, style="Sub.TLabel")
subtitle_label.pack()

# --- 8. إعداد التبويبات (Notebook) ---
tab_control = ttk.Notebook(root)
tab_control.pack(expand=1, fill="both", padx=30, pady=15)

tab_dashboard = ttk.Frame(tab_control, style="TFrame")
tab_cash = ttk.Frame(tab_control, style="TFrame")
tab_installment = ttk.Frame(tab_control, style="TFrame")
tab_customers = ttk.Frame(tab_control, style="TFrame")

tab_control.add(tab_dashboard, text="  لوحة التحكم  ")
tab_control.add(tab_cash, text="  نقدي (فاتورة جديدة)  ")
tab_control.add(tab_installment, text="  تقسيط (فاتورة وتسديد)  ")
tab_control.add(tab_customers, text="  كشف حساب العميل  ")

# --- دالة مساعدة لإنشاء واجهة نظيفة (تم إصلاح تمرير المتغير var) ---
def create_form_row(parent, label_text, row, var=None, item_autocomplete=False):
    label = ttk.Label(parent, text=label_text)
    label.grid(row=row, column=0, padx=10, pady=10, sticky="w")
    
    if label_text == "التفاصيل:":
        text_frame = tk.Frame(parent, bg=ENTRY_BG, bd=1, relief="solid")
        
        entry = tk.Text(text_frame, height=5, width=40, font=BASE_FONT, bg=ENTRY_BG, 
                        fg=ENTRY_FG, insertbackground=ACCENT_COLOR, relief="flat",
                        borderwidth=0, wrap="word", undo=True)
        
        entry.pack(padx=1, pady=1, fill="both", expand=True) 
        
        text_frame.grid(row=row, column=1, padx=10, pady=10, sticky="ew")
        return entry
    else:
        if item_autocomplete:
            entry = ttk.Combobox(parent, width=40, textvariable=var, font=BASE_FONT) 
            
            def autocomplete(event):
                current_text = entry.get().lower()
                if not current_text:
                    entry['values'] = tuple(known_items)
                else:
                    data = [item for item in known_items if current_text in item.lower()]
                    entry['values'] = tuple(data)
            
            entry.bind('<KeyRelease>', autocomplete)
            entry.bind('<FocusIn>', autocomplete)
        else:
            # تم تمرير var هنا لربط حقول الإدخال غير المرتبطة بالتحقق البصري بمتغير Tkinter
            # هذا يحل مشكلة الأزرار التي لا تعمل بسبب مدخلات فارغة.
            entry = ttk.Entry(parent, width=40, textvariable=var)
        
        entry.grid(row=row, column=1, padx=10, pady=10, sticky="ew")
        return entry

# --- 9. تبويب: لوحة التحكم (Dashboard) ---
dash_frame = ttk.Frame(tab_dashboard, padding=30)
dash_frame.pack(expand=True, fill="both")
dash_frame.columnconfigure(0, weight=1)

# إطار الفلاتر
filter_frame = ttk.Frame(dash_frame)
filter_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))

ttk.Label(filter_frame, text="تصفية الفترة:").grid(row=0, column=0, padx=10, sticky="w")
combo_period = ttk.Combobox(filter_frame, textvariable=current_filter_period, state="readonly", width=15, font=BASE_FONT)
combo_period['values'] = ("اليوم", "الأسبوع الحالي", "الشهر الحالي", "العام الحالي", "الكل")
combo_period.grid(row=0, column=1, padx=10)
combo_period.bind("<<ComboboxSelected>>", lambda e: update_dashboard())

ttk.Label(filter_frame, text="نوع العملية:").grid(row=0, column=2, padx=10, sticky="w")
combo_type = ttk.Combobox(filter_frame, textvariable=current_filter_type, state="readonly", width=15, font=BASE_FONT)
combo_type['values'] = ("الكل", "نقدي", "تقسيط")
combo_type.grid(row=0, column=3, padx=10)
combo_type.bind("<<ComboboxSelected>>", lambda e: update_dashboard())

ttk.Button(filter_frame, text="تحديث", command=update_dashboard, width=10).grid(row=0, column=4, padx=20)
ttk.Button(filter_frame, text="تصدير (CSV)", command=export_data_to_csv, width=15).grid(row=0, column=5, padx=20) 


text_dashboard = tk.Text(dash_frame, font=INVOICE_FONT, 
                         bg=FRAME_BG, 
                         fg=TEXT_COLOR,
                         relief="flat", 
                         borderwidth=1, 
                         highlightbackground=ENTRY_BG, 
                         state=tk.DISABLED,
                         wrap="word",
                         padx=20, 
                         pady=20) 
text_dashboard.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
dash_frame.rowconfigure(1, weight=1)


# --- 10. تبويب: المشتريات النقدية (زر الإضافة للأعلى) ---
cash_frame = ttk.Frame(tab_cash, padding=50) 
cash_frame.pack(expand=1, fill="both") 
cash_frame.columnconfigure(1, weight=1)

# Variables للتحقق من النوع
# المتغيرات الخاصة باسم العميل والمنتج غير مرتبطة بالتحقق البصري لذا نستخدم tk.StringVar
customer_name_var_cash = tk.StringVar() 
item_var_cash = tk.StringVar() 
price_var_cash = tk.DoubleVar(value=0.0)
quantity_var_cash = tk.IntVar(value=1)
cost_var_cash = tk.DoubleVar(value=0.0) 

# *** نقل الزر للأعلى (Row 0) ***
button_add_cash = ttk.Button(cash_frame, text="➕ إضافة عملية نقدية", command=add_cash_purchase)
button_add_cash.grid(row=0, column=0, columnspan=2, padx=10, pady=(0, 30), sticky="ew")

# حقول الإدخال تبدأ من الصف 1
entry_customer_name = create_form_row(cash_frame, "اسم العميل:", 1, var=customer_name_var_cash) # تم تمرير var
entry_item = create_form_row(cash_frame, "المنتج:", 2, var=item_var_cash, item_autocomplete=True) # تم تمرير var
entry_price = create_form_row(cash_frame, "السعر:", 3, price_var_cash)
entry_cost = create_form_row(cash_frame, "التكلفة (للوحدة):", 4, cost_var_cash) 
entry_quantity = create_form_row(cash_frame, "الكمية:", 5, quantity_var_cash)
entry_details = create_form_row(cash_frame, "التفاصيل:", 6)
cash_frame.rowconfigure(6, weight=1)

# ربط التحقق البصري
setup_validation(entry_price, price_var_cash)
setup_validation(entry_cost, cost_var_cash)
setup_validation(entry_quantity, quantity_var_cash, min_val=1)


# --- 11. تبويب: المشتريات بالتقسيط (ترتيب مُحسن) ---
inst_frame = ttk.Frame(tab_installment, padding=50) 
inst_frame.pack(expand=1, fill="both") 
inst_frame.columnconfigure(0, weight=1)
inst_frame.columnconfigure(1, weight=1)

# --- إطار تقسيم الواجهة (جديد) ---
input_frame = ttk.Frame(inst_frame)
input_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
input_frame.columnconfigure(1, weight=1)
input_frame.rowconfigure(9, weight=1)

payment_frame_wrapper = ttk.Frame(inst_frame)
payment_frame_wrapper.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
payment_frame_wrapper.columnconfigure(0, weight=1)
payment_frame_wrapper.rowconfigure(1, weight=1) # لضمان تمدد جزء التسديد في ال wrapper


# Variables للتحقق من النوع
customer_name_var_installment = tk.StringVar() 
item_var_installment = tk.StringVar()
price_var_installment = tk.DoubleVar(value=0.0)
quantity_var_installment = tk.IntVar(value=1)
cost_var_installment = tk.DoubleVar(value=0.0) 
down_payment_var = tk.DoubleVar(value=0.0) 
num_installments_var = tk.IntVar(value=1) 
interval_var = tk.StringVar(value="شهري") 

# =============================================================
# الجزء الأول: إدخال فاتورة تقسيط جديدة
# =============================================================

# الصف 0: العنوان 
ttk.Label(input_frame, text="**إضافة فاتورة تقسيط جديدة للمستخدم الجديد**", font=LABEL_FONT, style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky="ew")

entry_customer_name_installment = create_form_row(input_frame, "اسم العميل:", 1, var=customer_name_var_installment) # تم تمرير var
entry_item_installment = create_form_row(input_frame, "المنتج:", 2, var=item_var_installment, item_autocomplete=True) # تم تمرير var
entry_price_installment = create_form_row(input_frame, "السعر الكلي:", 3, price_var_installment)
entry_cost_installment = create_form_row(input_frame, "التكلفة (للوحدة):", 4, cost_var_installment) 
entry_quantity_installment = create_form_row(input_frame, "الكمية:", 5, quantity_var_installment)

# --- حقول الجدولة ---
entry_down_payment = create_form_row(input_frame, "الدفعة الأولى:", 6, down_payment_var)
entry_num_installments = create_form_row(input_frame, "عدد الأقساط:", 7, num_installments_var)
# حقل اختيار فترة التكرار
ttk.Label(input_frame, text="فترة التكرار:").grid(row=8, column=0, padx=10, pady=10, sticky="w")
combo_interval = ttk.Combobox(input_frame, textvariable=interval_var, state="readonly", width=38, font=BASE_FONT)
combo_interval['values'] = ("شهري", "ربع سنوي", "سنوي")
combo_interval.grid(row=8, column=1, padx=10, pady=10, sticky="ew")

entry_details_installment = create_form_row(input_frame, "التفاصيل:", 9) # row 9

button_add_installment = ttk.Button(input_frame, text="➕ إضافة فاتورة تقسيط جديدة", command=add_installment_purchase)
button_add_installment.grid(row=10, column=0, columnspan=2, padx=10, pady=30, sticky="ew")

# ربط التحقق البصري
setup_validation(entry_price_installment, price_var_installment)
setup_validation(entry_cost_installment, cost_var_installment)
setup_validation(entry_quantity_installment, quantity_var_installment, min_val=1)
setup_validation(entry_down_payment, down_payment_var)
setup_validation(entry_num_installments, num_installments_var, min_val=0)


# =============================================================
# الجزء الثاني: تسديد الأقساط (مُحسن)
# =============================================================
payment_frame = ttk.Frame(payment_frame_wrapper, style="TFrame")
payment_frame.grid(row=0, column=0, sticky='new', padx=10, pady=10)
payment_frame.columnconfigure(1, weight=1)

ttk.Label(payment_frame, text="**تسديد أقساط مستحقة**", font=LABEL_FONT, style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 15))

ttk.Label(payment_frame, text="اختر الفاتورة المستحقة:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
combo_invoice_installment = ttk.Combobox(payment_frame, font=BASE_FONT, state="readonly", width=40)
combo_invoice_installment.grid(row=1, column=1, padx=10, pady=10, sticky="ew")

ttk.Label(payment_frame, text="المبلغ المراد دفعه ($):").grid(row=2, column=0, padx=10, pady=10, sticky="w")
entry_installment_amount = ttk.Entry(payment_frame)
entry_installment_amount.grid(row=2, column=1, padx=10, pady=10, sticky="ew")

button_pay_installment = ttk.Button(payment_frame, text="تسديد القسط الآن", command=pay_installment)
button_pay_installment.grid(row=3, column=0, columnspan=2, padx=10, pady=30, sticky="ew")


# --- 12. تبويب: العملاء (كشف الحساب) ---
cust_frame = ttk.Frame(tab_customers, padding=30)
cust_frame.pack(expand=1, fill="both")
cust_frame.columnconfigure(0, weight=1) 
cust_frame.rowconfigure(2, weight=1) 

cust_select_frame = ttk.Frame(cust_frame)
cust_select_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
cust_select_frame.columnconfigure(1, weight=1)

ttk.Label(cust_select_frame, text="اختر العميل لعرض كشف الحساب/الفاتورة:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
combo_customer = ttk.Combobox(cust_select_frame, font=BASE_FONT, state="readonly")
combo_customer.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
combo_customer.bind("<<ComboboxSelected>>", show_customer_details)


# إطار الأزرار الجديدة
button_action_frame = ttk.Frame(cust_frame)
button_action_frame.grid(row=1, column=0, sticky="ew", pady=(10, 20))
button_action_frame.columnconfigure(0, weight=1)
button_action_frame.columnconfigure(1, weight=1)

# الزر الأول: إضافة دفعة (اختصار لعملية التسديد)
button_add_installment_action = ttk.Button(
    button_action_frame, 
    text="💰 إضافة دفعة قسط للعميل المختار", 
    command=navigate_to_payment, 
    style="TButton"
)
button_add_installment_action.grid(row=0, column=0, padx=(10, 5), pady=5, sticky="ew")

# الزر الثاني: طباعة/تصدير PDF
button_print_statement = ttk.Button(
    button_action_frame, 
    text="🖨️ طباعة/PDF كشف الحساب", 
    command=print_customer_statement, 
    style="TButton"
)
button_print_statement.grid(row=0, column=1, padx=(5, 10), pady=5, sticky="ew")


# خانة عرض الفاتورة (تصميم 'سايبر' محسّن)
text_customer_details = tk.Text(cust_frame, font=INVOICE_FONT, 
                                 bg=BG_COLOR, 
                                 fg=ACCENT_COLOR, 
                                 relief="flat", 
                                 borderwidth=1, 
                                 highlightbackground=FRAME_BG, 
                                 state=tk.DISABLED,
                                 wrap="word",
                                 padx=10, 
                                 pady=10) 
text_customer_details.grid(row=2, column=0, sticky="nsew") 

# تحديد ألوان لتمييز النص داخل خانة عرض الفاتورة/كشف الحساب
text_customer_details.tag_config("tag_invoice_start", foreground=ACCENT_COLOR, font=(INVOICE_FONT[0], INVOICE_FONT[1], 'bold'))
text_customer_details.tag_config("tag_normal", foreground=TEXT_COLOR)
text_customer_details.tag_config("tag_green", foreground=SUCCESS_COLOR) 
text_customer_details.tag_config("tag_orange", foreground=ACCENT_COLOR) 
text_customer_details.tag_config("tag_error", foreground=ERROR_COLOR) 
text_customer_details.tag_config("tag_profit_text", foreground=PROFIT_COLOR) 

# تحديد ألوان لتمييز النص داخل لوحة التحكم
text_dashboard.tag_config("tag_dashboard_title", foreground=ACCENT_COLOR, font=(INVOICE_FONT[0], INVOICE_FONT[1], 'bold'))
text_dashboard.tag_config("tag_dashboard_sales", foreground="#6CB6FF") 
text_dashboard.tag_config("tag_dashboard_collected", foreground=SUCCESS_COLOR) 
text_dashboard.tag_config("tag_dashboard_profit", foreground=PROFIT_COLOR) 
text_dashboard.tag_config("tag_dashboard_profit_total", foreground=PROFIT_COLOR, font=(INVOICE_FONT[0], INVOICE_FONT[1], 'bold'))
text_dashboard.tag_config("tag_dashboard_due", foreground=ERROR_COLOR) 
text_dashboard.tag_config("tag_dashboard_footer", foreground=TEXT_COLOR)
text_dashboard.tag_config("tag_alert_due_soon", foreground=ALERT_DUE_SOON, font=(INVOICE_FONT[0], INVOICE_FONT[1], 'bold'))

# --- 13. بدء التشغيل ---
load_data() 
update_customer_list() 
update_dashboard() 

# ربط تحديث لوحة التحكم عند تغيير التبويب
def on_tab_change(event):
    if tab_control.tab(tab_control.select(), "text").strip() == "لوحة التحكم":
        update_dashboard()
    elif tab_control.tab(tab_control.select(), "text").strip() == "تقسيط (فاتورة وتسديد)":
        show_installment_invoices()

tab_control.bind("<<NotebookTabChanged>>", on_tab_change)

root.mainloop()