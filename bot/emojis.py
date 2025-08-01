# -*- coding: utf-8 -*-
"""
ملف الإيموجيات - يمكنك تعديل الإيموجيات هنا بسهولة
"""

class Emojis:
    """فئة تحتوي على جميع الإيموجيات المستخدمة في البوت"""
    
    # إيموجيات المتجر والمنتجات
    STORE = "🛒"
    TICKET = "🎫"
    DESIGN = "🎨"
    NITRO = "<a:1052639639695015996:1386761240793190582>"
    ACCOUNTS = "<:FancyPepe:1382425385756659762>"
    OTHER = "<:z_RTN_HastagRed:1400526693751328768>"
    
    # إيموجيات طرق الدفع
    CREDIT = "💳"
    PAYPAL = "🅿️"
    BANK = "🏦"
    
    # إيموجيات النظام
    SUCCESS = "✅"
    ERROR = "❌"
    WARNING = "⚠️"
    INFO = "ℹ️"
    LOADING = "⏳"
    
    # إيموجيات النقاط والمكافآت
    POINTS = "🎁"
    STAR = "⭐"
    GOLD = "🏆"
    
    # إيموجيات التفاعل
    LIKE = "👍"
    DISLIKE = "👎"
    HEART = "❤️"
    FIRE = "🔥"
    
    # إيموجيات التذاكر والدعم
    OPEN_TICKET = "🎫"
    CLOSE_TICKET = "🔒"
    STAFF = "👨‍💼"
    CUSTOMER = "👤"
    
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
    ONE = "<:11289one:1400522446276263936>"
    TWO = "<:59886two:1400522448364896396>"
    THREE = "<:92214three:1400522450864701467>"
    FOUR = "<:84104four:1400522453888929943>"
    FIVE = "<:95974five:1400522455813980352>"
    
    # إيموجيات إضافية للتصميم
    LOGO = "<a:discord_logo:1400522458397675663>"
    BANNER = "<:white_rules:1400522461228957908>"
    AVATAR = "<a:white_fire:1400522464169038047>"
    
    # إيموجيات الحسابات والمنصات
    NETFLIX = "<:Netflix:1400522652879425727>"
    SPOTIFY = "<:SpotifyLogo:1400522466903982170>"
    DISNEY = "<:disney:1381720534022225972>"
    ADOBE = "🎨"
    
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