import json
import os
from typing import Optional, Dict, Any

class Config:
    """Configuration management for the Discord store bot"""
    
    def __init__(self):
        self.config_file = "config.json"
        self.default_config = {
            "tax_percentage": 5.0,
            "commission_percentage": 10.0,  # نسبة العمولة من كل بيعة
            "points_per_dollar": 1.0,
            "ticket_category_id": None,
            "ticket_logs_channel_id": None,
            "sales_logs_channel_id": None,
            "feedback_channel_id": None,
            "admin_log_channel_id": None,
            "staff_role_id": None,
            "admin_role_id": None,
            "shop_channel_id": None,
            "payment_methods": {
                "credit": {
                    "enabled": True,
                    "channel_id": None,
                    "responsible_user": None
                },
                "paypal": {
                    "enabled": True,
                    "email": "your-paypal@email.com"
                },
                "bank_transfer": {
                    "enabled": True,
                    "bank_name": "اسم البنك",
                    "account_number": "رقم الحساب",
                    "account_holder": "اسم المستفيد"
                }
            },
            "products": {
                "تصميم": {
                    "available": True,
                    "base_price": 10.0,
                    "subcategories": {
                        "لوقو": {"available": True, "price": 15.0},
                        "بانر": {"available": True, "price": 12.0},
                        "أفاتار": {"available": True, "price": 8.0}
                    }
                },
                "نيترو": {
                    "available": True,
                    "base_price": 5.0,
                    "subcategories": {
                        "نيترو بيسك - شهر": {"available": True, "price": 3.0},
                        "نيترو بيسك - سنة": {"available": True, "price": 30.0},
                        "قيمنق - شهر": {"available": True, "price": 10.0},
                        "قيمنق - سنة": {"available": True, "price": 100.0}
                    }
                },
                "فيزا": {
                    "available": True,
                    "base_price": 0.0,
                    "subcategories": {
                        "تفعيل داخل حساب": {"available": True, "price": 20.0},
                        "تفعيل لوحدك": {"available": True, "price": 25.0}
                    }
                },
                "حسابات": {
                    "available": True,
                    "base_price": 5.0,
                    "subcategories": {
                        "Netflix": {"available": True, "price": 15.0},
                        "Spotify": {"available": True, "price": 10.0},
                        "Disney+": {"available": True, "price": 12.0}
                    }
                },
                "بوستات": {
                    "available": True,
                    "base_price": 0.0,
                    "subcategories": {
                        "7 بوست - شهر واحد": {"available": True, "price": 15.0},
                        "7 بوست - 3 أشهر": {"available": True, "price": 40.0},
                        "14 بوست - شهر واحد": {"available": True, "price": 25.0},
                        "14 بوست - 3 أشهر": {"available": True, "price": 70.0}
                    }
                },
                "أخرى": {
                    "available": True,
                    "base_price": 0.0,
                    "subcategories": {}
                }
            }
        }
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                # Merge with default config to ensure all keys exist
                return {**self.default_config, **config}
            else:
                self.save_config(self.default_config)
                return self.default_config.copy()
        except Exception as e:
            print(f"خطأ في تحميل الإعدادات: {e}")
            return self.default_config.copy()
    
    def save_config(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Save configuration to file"""
        try:
            config_to_save = config or self.config
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_to_save, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"خطأ في حفظ الإعدادات: {e}")
            return False
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any) -> bool:
        """Set configuration value"""
        try:
            keys = key.split('.')
            config = self.config
            for k in keys[:-1]:
                if k not in config:
                    config[k] = {}
                config = config[k]
            config[keys[-1]] = value
            return self.save_config()
        except Exception as e:
            print(f"خطأ في تعديل الإعدادات: {e}")
            return False
    
    def update_setup(self, **kwargs) -> bool:
        """Update setup configuration"""
        try:
            for key, value in kwargs.items():
                if hasattr(value, 'id'):
                    self.config[f"{key}_id"] = value.id
                else:
                    self.config[key] = value
            return self.save_config()
        except Exception as e:
            print(f"خطأ في تحديث إعدادات الإعداد: {e}")
            return False
    
    def is_setup_complete(self) -> bool:
        """Check if bot setup is complete"""
        required_fields = [
            'ticket_category_id',
            'ticket_logs_channel_id',
            'sales_logs_channel_id',
            'staff_role_id',
            'shop_channel_id'
        ]
        return all(self.config.get(field) is not None for field in required_fields)
