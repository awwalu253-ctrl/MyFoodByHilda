from datetime import datetime
from . import db

class MenuCategory(db.Model):
    __tablename__ = 'menu_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(200))
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('MenuItem', backref='category', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'image_url': self.image_url,
            'display_order': self.display_order,
            'is_active': self.is_active,
            'item_count': len(self.items) if self.items else 0
        }
    
    def __repr__(self):
        return f'<MenuCategory {self.name}>'


class MenuItem(db.Model):
    __tablename__ = 'menu_items'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    image_url = db.Column(db.String(200))
    category_id = db.Column(db.Integer, db.ForeignKey('menu_categories.id'), nullable=False, index=True)
    is_available = db.Column(db.Boolean, default=True, index=True)
    is_featured = db.Column(db.Boolean, default=False, index=True)
    ingredients = db.Column(db.Text)
    cooking_time = db.Column(db.Integer)  # in minutes
    calories = db.Column(db.Integer)
    discount_percentage = db.Column(db.Float, default=0.0)
    discounted_price = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='menu_item', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.calculate_discounted_price()
    
    def calculate_discounted_price(self):
        """Calculate discounted price if discount is applied"""
        if self.discount_percentage > 0:
            self.discounted_price = self.price * (1 - self.discount_percentage / 100)
        else:
            self.discounted_price = None
    
    def get_current_price(self):
        """Get current price (discounted if available)"""
        return self.discounted_price if self.discounted_price else self.price
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'price': self.price,
            'current_price': self.get_current_price(),
            'image_url': self.image_url,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'is_available': self.is_available,
            'is_featured': self.is_featured,
            'ingredients': self.ingredients,
            'cooking_time': self.cooking_time,
            'calories': self.calories,
            'discount_percentage': self.discount_percentage,
            'has_discount': self.discount_percentage > 0
        }
    
    def __repr__(self):
        return f'<MenuItem {self.name}>'