import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

# Initialize Flask app
app = Flask(__name__)

# Configure from config.py
app.config.from_object('config.Config')

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Database Models
class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    expenses = db.relationship('Expense', backref='category', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Category {self.name}>'

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200), nullable=True)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)

    def __repr__(self):
        return f'<Expense {self.amount} on {self.date} in Category {self.category_id}>'

# Database Setup and Seeding
with app.app_context():
    db.create_all() # Create tables if they don't exist

    # Seed initial categories if none exist
    if not Category.query.first():
        default_categories = ['Food', 'Transport', 'Utilities', 'Entertainment', 'Shopping', 'Health', 'Education', 'Rent']
        for cat_name in default_categories:
            category = Category(name=cat_name)
            db.session.add(category)
        db.session.commit()
        print("Default categories seeded.")

# Context processor to make all categories available in templates (e.g., for navigation)
@app.context_processor
def inject_global_categories():
    return dict(global_categories=Category.query.order_by(Category.name).all())

@app.route("/")
def index():
    expenses_query = Expense.query.order_by(Expense.date.desc())
    
    category_id_param = request.args.get('category_id')
    if category_id_param:
        try:
            category_id = int(category_id_param)
            expenses_query = expenses_query.filter_by(category_id=category_id)
        except ValueError:
            flash("Invalid category filter provided.", "warning")
            return redirect(url_for('index'))

    expenses = expenses_query.all()
    categories = Category.query.order_by(Category.name).all() # For filter dropdown

    return render_template("index.html", expenses=expenses, categories=categories)

@app.route("/add", methods=["GET", "POST"])
def add_expense():
    categories = Category.query.order_by(Category.name).all()
    form_data = request.form # Store form data to re-populate on error

    if request.method == "POST":
        amount_str = request.form.get('amount')
        description = request.form.get('description')
        date_str = request.form.get('date')
        category_id_str = request.form.get('category_id')

        # Input validation
        if not all([amount_str, date_str, category_id_str]):
            flash("All fields except description are required.", "danger")
            return render_template("add_expense.html", categories=categories, form_data=form_data), 400

        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("Amount must be a positive number.")
        except ValueError as e:
            flash(f"Invalid amount: {e}", "danger")
            return render_template("add_expense.html", categories=categories, form_data=form_data), 400

        try:
            expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            flash("Invalid date format. Please use YYYY-MM-DD.", "danger")
            return render_template("add_expense.html", categories=categories, form_data=form_data), 400

        try:
            category_id = int(category_id_str)
            if not Category.query.get(category_id):
                raise ValueError("Selected category does not exist.")
        except ValueError as e:
            flash(f"Invalid category: {e}", "danger")
            return render_template("add_expense.html", categories=categories, form_data=form_data), 400

        new_expense = Expense(
            amount=amount,
            description=description if description else None,
            date=expense_date,
            category_id=category_id
        )

        try:
            db.session.add(new_expense)
            db.session.commit()
            flash("Expense added successfully!", "success")
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f"An error occurred while adding the expense: {e}", "danger")
            return render_template("add_expense.html", categories=categories, form_data=form_data), 500

    return render_template("add_expense.html", categories=categories)

@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    expense_to_delete = Expense.query.get(expense_id)

    if not expense_to_delete:
        flash("Expense not found.", "danger")
    else:
        try:
            db.session.delete(expense_to_delete)
            db.session.commit()
            flash("Expense deleted successfully!", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"An error occurred while deleting the expense: {e}", "danger")

    return redirect(url_for('index'))

@app.route("/summary")
def summary():
    summary_data = db.session.query(
        Category.name,
        func.sum(Expense.amount).label('total_spent')
    ).join(Expense).group_by(Category.name).order_by(Category.name).all()

    return render_template("summary.html", summary_data=summary_data)

if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))