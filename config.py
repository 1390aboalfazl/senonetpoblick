import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

SQLALCHEMY_DATABASE_URI = "sqlite:///database.db"

ADMIN_USERNAME = "adminS"
ADMIN_PASSWORD = "Re12345re"

SECRET_KEY = os.getenv("SECRET_KEY", ",kbcxjsdcx!@@#$#@$q9223w0#sdxslz1")

PAYMENT_MERCHANT = "sandbox"
PAYMENT_CALLBACK = "http://localhost:5000/verify"
PAYMENT_FIRST_REQUEST_URL = 'https://sandbox.shepa.com/api/v1/token'
PAYMENT_VERIFY_REQUEST_URL = 'https://sandbox.shepa.com/api/v1/verify'

SITE_NAME = "سینو نت"
ABOUT_PAGE_HTML = """
 <p>سامانه کافینت آنلاین. انجام تمام خدمات کافینتی از جمله سبتنام کتب درسی،سبتنام مدارس،نوبت تعویز پلاک،انجام پرژه دانشگاه/مدرسه(وردوپاورپوینت،پروژه هایه ساده پایتون)،ساخت سایت اختساسی شما،ساخت ربات بله و تلگرام،و... اینجا بدونه مراجعه به جای خاصی کار هات رو راه بندازی</p>
    <ul>
        <li><a href="tel:09135696274">09135696274</a></li>
        <li></li>
    </ul>
"""
feature1 = "تهویل سریع"
feature2 = "پشتیبانی فعال"
feature3 = "پرداخت ایمن"
feature5 = "یک ماه پشتیبانی رایگان"

# file haye daroone static/image ra ham barresi konid  <li><a href="tel:0213762369">0213762369</a></li>  <input type="number" value="{{ product.price }}" name="price" placeholder="قیمت محصول">   <input type="number" name="price" placeholder="قیمت محصول">

"""
 <a class="add-to-cart-btn2 icon" href="/add-to-cart?id={{ product.id }}"> افزودن به سبد خرید <img
                        src="{{ url_for('static',filename="theme-image/cart.png") }}"></a>
"""
