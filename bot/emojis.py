# -*- coding: utf-8 -*-
"""
ملف الإيموجيات - يمكنك تعديل الإيموجيات هنا بسهولة
"""

class Emojis:
    """فئة تحتوي على جميع الإيموجيات المستخدمة في البوت"""
    
    # إيموجيات المتجر والمنتجات
    STORE = "🛒"  # متجر
    TICKET = "🎫"  # تذكرة
    DESIGN = "✏️"  # تصميم
    NITRO = "💎"  # نيترو
    ACCOUNTS = "📚"  # أكانت
    OTHER = "📦"  # أخرى
    
    # إيموجيات طرق الدفع
    CREDIT = "💳"
    PAYPAL = "🅿️"
    BANK = "🏦"
    
    # إيموجيات النظام
    SUCCESS = "✅"  # نجح
    ERROR = "❌"  # خطأ
    WARNING = "⚠️"  # تحذير
    INFO = "ℹ️"  # معلومات
    LOADING = "⏳"  # تحميل
    
    # إيموجيات النقاط والمكافآت
    POINTS = "🎁"  # نقاط
    STAR = "⭐"  # نجمة
    GOLD = "🏆"  # ذهب
    
    # إيموجيات التفاعل
    LIKE = "👍"
    DISLIKE = "👎"
    HEART = "❤️"
    FIRE = "🔥"
    
    # إيموجيات التذاكر والدعم
    OPEN_TICKET = "🎫"  # فتح تذكرة
    CLOSE_TICKET = "❌"  # إغلاق تذكرة
    STAFF = "👤"  # موظف
    CUSTOMER = "👤"  # عميل
    
    # إيموجيات المبيعات واللوقات
    SALE = "📈"
    LOG = "📋"
    TRANSCRIPT = "📄"
    STATS = "📊"
    
    # إيموجيات الوقت والتاريخ
    CALENDAR = "📅"
    CLOCK = "🕐"
    DATE = "📆"
    
    # إيموجيات الاتصال والرسائل
    MESSAGE = "💬"
    EMAIL = "📧"
    PHONE = "📞"
    NOTIFICATION = "🔔"
    
    # إيموجيات الإعدادات والإدارة
    SETTINGS = "⚙️"
    ADMIN = "👑"
    TOOLS = "🔧"
    SHIELD = "🛡️"
    
    # إيموجيات خاصة بالنيترو
    NITRO_BASIC = "💜"
    NITRO_GAMING = "🎮"
    MONTHLY = "📅"
    YEARLY = "📆"
    
    # إيموجيات التقييم والمراجعة
    FEEDBACK = "💭"
    REVIEW = "📝"
    RATING = "⭐"
    
    # إيموجيات الأرقام (للاستخدام في القوائم)
    ONE = "1️⃣"
    TWO = "2️⃣"
    THREE = "3️⃣"
    FOUR = "4️⃣"
    FIVE = "5️⃣"
    
    # إيموجيات إضافية للتصميم
    LOGO = "✏️"  # لوقو
    BANNER = "🖼️"  # بانر
    AVATAR = "👤"  # أفاتار
    
    # إيموجيات الحسابات والمنصات
    NETFLIX = "📺"  # نتفلكس
    SPOTIFY = "🎵"  # سبوتيفاي
    DISNEY = "🏰"  # ديزني
    ADOBE = "🎨"  # أدوبي
    
    @classmethod
    def get_product_emoji(cls, product_name: str) -> str:
        """الحصول على إيموجي المنتج بناءً على اسمه"""
        product_emojis = {
            "تصميم": cls.DESIGN,
            "نيترو": cls.NITRO,
            "حسابات": cls.ACCOUNTS,
            "أخرى": cls.OTHER,
            "لوقو": cls.LOGO,
            "بانر": cls.BANNER,
            "أفاتار": cls.AVATAR,
            "netflix": cls.NETFLIX,
            "spotify": cls.SPOTIFY,
            "disney+": cls.DISNEY,
            "adobe": cls.ADOBE,
            # Support for English names too
            "design": cls.DESIGN,
            "nitro": cls.NITRO,
            "accounts": cls.ACCOUNTS,
            "other": cls.OTHER,
            "logo": cls.LOGO,
            "banner": cls.BANNER,
            "avatar": cls.AVATAR
        }
        return product_emojis.get(product_name.lower(), cls.OTHER)
    
    @classmethod
    def get_payment_emoji(cls, payment_method: str) -> str:
        """الحصول على إيموجي طريقة الدفع"""
        payment_emojis = {
            "credit": cls.CREDIT,
            "paypal": cls.PAYPAL,
            "bank_transfer": cls.BANK,
            "تحويل بنكي": cls.BANK
        }
        return payment_emojis.get(payment_method.lower(), cls.CREDIT)
    
    @classmethod
    def get_status_emoji(cls, status: str) -> str:
        """الحصول على إيموجي الحالة"""
        status_emojis = {
            "success": cls.SUCCESS,
            "error": cls.ERROR,
            "warning": cls.WARNING,
            "info": cls.INFO,
            "loading": cls.LOADING
        }
        return status_emojis.get(status.lower(), cls.INFO)