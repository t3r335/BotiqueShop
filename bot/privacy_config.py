"""
Privacy configuration for Discord Store Bot
نظام الخصوصية لبوت المتجر
"""

class PrivacySettings:
    """إعدادات الخصوصية للبوت"""
    
    def __init__(self):
        self.settings = {
            # إخفاء تفاعلات المنتجات
            "hide_product_selections": True,
            
            # إخفاء تفاصيل الدفع
            "hide_payment_methods": True,
            
            # إخفاء الأسعار في الرسائل العامة
            "hide_prices_public": True,
            
            # إخفاء أسماء المنتجات في السجلات العامة
            "hide_product_names_logs": False,
            
            # استخدام الرسائل المؤقتة للتفاعلات الحساسة
            "use_ephemeral_messages": True,
            
            # إخفاء تفاصيل العمولة عن العملاء
            "hide_commission_from_customers": True,
            
            # السماح للعملاء برؤية سجل مشترياتهم فقط
            "customers_see_own_purchases_only": True,
            
            # إخفاء إحصائيات المبيعات عن غير الموظفين
            "hide_sales_stats_from_non_staff": True
        }
    
    def get(self, setting_name: str, default=False) -> bool:
        """الحصول على إعداد خصوصية معين"""
        return self.settings.get(setting_name, default)
    
    def set(self, setting_name: str, value: bool):
        """تعيين إعداد خصوصية"""
        if setting_name in self.settings:
            self.settings[setting_name] = value
            return True
        return False
    
    def get_all_settings(self) -> dict:
        """الحصول على جميع إعدادات الخصوصية"""
        return self.settings.copy()
    
    def is_interaction_private(self, interaction_type: str) -> bool:
        """تحديد ما إذا كان التفاعل يجب أن يكون خاص"""
        private_interactions = {
            "product_selection": self.get("hide_product_selections"),
            "payment_method": self.get("hide_payment_methods"),
            "price_display": self.get("hide_prices_public"),
            "purchase_details": self.get("use_ephemeral_messages")
        }
        
        return private_interactions.get(interaction_type, True)
    
    def should_hide_from_user(self, content_type: str, user_role: str) -> bool:
        """تحديد ما إذا كان يجب إخفاء المحتوى عن المستخدم"""
        role_permissions = {
            "customer": {
                "commission_details": self.get("hide_commission_from_customers"),
                "sales_stats": self.get("hide_sales_stats_from_non_staff"),
                "other_purchases": self.get("customers_see_own_purchases_only")
            },
            "staff": {
                "commission_details": False,
                "sales_stats": False,
                "other_purchases": False
            },
            "admin": {
                "commission_details": False,
                "sales_stats": False,
                "other_purchases": False
            }
        }
        
        user_permissions = role_permissions.get(user_role, role_permissions["customer"])
        return user_permissions.get(content_type, True)