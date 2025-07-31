# -*- coding: utf-8 -*-
"""
ملف الإيموجيات - يمكنك تعديل الإيموجيات هنا بسهولة
"""

class Emojis:
    """فئة تحتوي على جميع الإيموجيات المستخدمة في البوت"""
    
    # إيموجيات المتجر والمنتجات
    STORE = "<:emoji_58:1400590844993601726>"  # متجر
    TICKET = "<:emoji_72:1400601676464918728>"  # تذكرة
    DESIGN = "<:emoji_61:1400590974966567123>"  # تصميم
    NITRO = "<:emoji_62:1400591007124553808>"  # نيترو
    ACCOUNTS = "<:emoji_60:1400590916020076774>"  # أكانت
    OTHER = "<:emoji_59:1400590877872750672>"  # أخرى
    
    # إيموجيات طرق الدفع
    CREDIT = "<:ProBotcredit:1381720511142301868>"
    PAYPAL = "<:emoji_63:1400591033431232586>"
    BANK = "<:emoji_65:1400591092797280380>"
    
    # إيموجيات النظام
    SUCCESS = "<:emoji_73:1400603432078938284>"  # نجح
    ERROR = "<:emoji_73:1400603416157487117>"  # خطأ
    WARNING = "<:emoji_77:1400603513364418681>"  # تحذير
    INFO = "<:emoji_75:1400603486827184140>"  # معلومات
    LOADING = "<:emoji_74:1400603463070650448>"  # تحميل
    
    # إيموجيات النقاط والمكافآت
    POINTS = "<:emoji_77:1400603533484757002>"  # نقاط
    
    # إيموجيات التفاعل
    LIKE = "<:emoji_73:1400603432078938284>"
    DISLIKE = "<:emoji_73:1400603416157487117>"
    HEART = "❤️"
    FIRE = "🔥"
    
    # إيموجيات التذاكر والدعم
    OPEN_TICKET = "<:emoji_72:1400601676464918728>"  # فتح تذكرة
    CLOSE_TICKET = "<:emoji_73:1400603416157487117>"  # إغلاق تذكرة
    STAFF = "<:emoji_60:1400590916020076774>"  # موظف
    CUSTOMER = "<:emoji_60:1400590916020076774>"  # عميل
    
    # إيموجيات المبيعات واللوقات
    SALE = "<:emoji_77:1400603533484757002>"
    LOG = "🔧"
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
    NITRO_BASIC = "<:nitroBasic:1381745308194570240>"
    NITRO_GAMING = " <a:1052639639695015996:1386761240793190582> "
    MONTHLY = "<:emoji_80:1400607926372008005>"
    YEARLY = "<:emoji_81:1400607944034488441>"
    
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
    NETFLIX = "<:Netflix:1400522652879425727>"  # نتفلكس
    SPOTIFY = "<:SpotifyLogo:1400522466903982170>"  # سبوتيفاي
    DISNEY = "<:disney:1381720534022225972>"  # ديزني
    ADOBE = "<:emoji_61:1400590974966567123>"  # أدوبي
    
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