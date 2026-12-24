"""
RemindME - Forms
================
Defines all Flask-WTF forms used by the RemindME application.
Each form handles its own validation; the routes in main.py only
call validate_on_submit() and read the cleaned data.

The Login and Edit forms use custom field ids ('login_...', 'edit_...'),
because they share a page with another form that has the same field names.
Without unique ids, clicking a label would activate the wrong field.
"""

from datetime import date
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, FloatField, BooleanField, TextAreaField, DateField
from wtforms.validators import DataRequired, InputRequired, Email, EqualTo, Length, NumberRange, ValidationError


CATEGORIES = [
    ('Entertainment', 'Entertainment'), ('Music', 'Music'),
    ('Gaming', 'Gaming'), ('Software & Productivity', 'Software & Productivity'),
    ('Cloud Storage', 'Cloud Storage'), ('News & Media', 'News & Media'),
    ('Health & Fitness', 'Health & Fitness'), ('Education', 'Education'),
    ('Food & Delivery', 'Food & Delivery'), ('Shopping', 'Shopping'),
    ('Finance', 'Finance'), ('VPN & Security', 'VPN & Security'),
    ('Other', 'Other')
]

REMINDER_CHOICES = [
    ('1', '1 day before'), ('3', '3 days before'), ('7', '7 days before'),
    ('14', '14 days before'), ('30', '30 days before')
]


class RegisterForm(FlaskForm):
    """
    Registration form.
    Collects name, email, preferred currency, and password (with confirmation).
    Currency is set once here and applies to all subscription entries for this user.
    """
    name     = StringField('Full Name',          validators=[DataRequired(), Length(min=2, max=100)])
    email    = StringField('Email',              validators=[DataRequired(), Email()])
    currency = SelectField('Currency',           choices=[('EUR', '€ Euro'), ('USD', '$ US Dollar'), ('GBP', '£ British Pound')])
    password = PasswordField('Password',         validators=[DataRequired(), Length(min=6, message='Password must be at least 6 characters.')])
    confirm  = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match.')])
    submit   = SubmitField('Create Account')


class LoginForm(FlaskForm):
    """
    Login form.
    Authenticates the user by email and password against the stored hash.
    """
    email    = StringField('Email',      validators=[DataRequired(), Email()], id='login_email')
    password = PasswordField('Password', validators=[DataRequired()], id='login_password')
    submit   = SubmitField('Log In', id='login_submit')


class SubscriptionAddForm(FlaskForm):
    """
    Add new subscription form.
    All fields map directly to the Subscription model.
    """
    name          = StringField('Name',          validators=[DataRequired(), Length(max=100)])
    category      = SelectField('Category',      choices=CATEGORIES)
    billing_cycle = SelectField('Billing',       choices=[('monthly', 'Monthly'), ('yearly', 'Yearly')])
    cost          = FloatField('Cost',           validators=[DataRequired(), NumberRange(min=0.01, message='Cost must be greater than 0.')])
    renewal_date  = DateField('Renewal Date',    validators=[DataRequired()])
    reminder_days = SelectField('Remind me',     choices=REMINDER_CHOICES)
    auto_renew    = BooleanField('Auto-Renew')
    notes         = TextAreaField('Notes',       validators=[Length(max=500)])
    submit        = SubmitField('Add Subscription')

    def validate_renewal_date(self, field):
        """Prevents adding a subscription with a renewal date in the past or today."""
        if field.data and field.data <= date.today():
            raise ValidationError('Renewal date must be in the future.')


class SubscriptionEditForm(FlaskForm):
    """
    Edit existing subscription form.
    Same fields as Add, with the addition of Status so the user
    can manually set a subscription to Canceled.
    """
    name          = StringField('Name',          validators=[DataRequired(), Length(max=100)], id='edit_name')
    category      = SelectField('Category',      choices=CATEGORIES, id='edit_category')
    billing_cycle = SelectField('Billing',       choices=[('monthly', 'Monthly'), ('yearly', 'Yearly')], id='edit_billing_cycle')
    cost          = FloatField('Cost',           validators=[DataRequired(), NumberRange(min=0.01)], id='edit_cost')
    renewal_date  = DateField('Renewal Date',    validators=[DataRequired()], id='edit_renewal_date')
    reminder_days = SelectField('Remind me',     choices=REMINDER_CHOICES, id='edit_reminder_days')
    status        = SelectField('Status',        choices=[('active', 'Active'), ('canceled', 'Canceled'), ('expired', 'Expired')], id='edit_status')
    # Note: 'Expired' is set automatically by the app when renewal_date passes and auto_renew is OFF.
    # It is listed here only so that an already expired subscription can still be edited.
    auto_renew    = BooleanField('Auto-Renew', id='edit_auto_renew')
    notes         = TextAreaField('Notes',       validators=[Length(max=500)], id='edit_notes')
    submit        = SubmitField('Save Changes', id='edit_submit')


class FreeTrialAddForm(FlaskForm):
    # Add new free trial form.
    # expiry_date is calculated automatically: start_date + trial_days.
    name          = StringField('Name',            validators=[DataRequired(), Length(max=100)])
    trial_type    = SelectField('Type',            choices=[('service', 'Service (recurring after trial)'), ('one_time', 'One-time purchase')])
    trial_days    = SelectField('Trial Duration',  choices=[('7', '7 days'), ('14', '14 days'), ('30', '30 days')])
    start_date    = DateField('Start Date',        validators=[DataRequired()])
    cost_after    = FloatField('Cost after trial (type 0 if free)', validators=[InputRequired(), NumberRange(min=0)], default=0)
    reminder_days = SelectField('Remind me',       choices=REMINDER_CHOICES, default='3')
    submit        = SubmitField('Add Free Trial')


class FreeTrialEditForm(FlaskForm):
    # Edit existing free trial form.
    # Includes status so user can manually set Canceled or Converted.
    name          = StringField('Name',            validators=[DataRequired(), Length(max=100)], id='edit_name')
    trial_type    = SelectField('Type',            choices=[('service', 'Service (recurring after trial)'), ('one_time', 'One-time purchase')], id='edit_trial_type')
    trial_days    = SelectField('Trial Duration',  choices=[('7', '7 days'), ('14', '14 days'), ('30', '30 days')], id='edit_trial_days')
    start_date    = DateField('Start Date',        validators=[DataRequired()], id='edit_start_date')
    cost_after    = FloatField('Cost after trial (type 0 if free)', validators=[InputRequired(), NumberRange(min=0)], default=0, id='edit_cost_after')
    reminder_days = SelectField('Remind me',       choices=REMINDER_CHOICES, id='edit_reminder_days')
    status        = SelectField('Status',          choices=[('active', 'Active'), ('canceled', 'Canceled'), ('converted', 'Converted'), ('expired', 'Expired')], id='edit_status')
    submit        = SubmitField('Save Changes', id='edit_submit')


class TaskAddForm(FlaskForm):
    # Add new general task form.
    title         = StringField('Task',      validators=[DataRequired(), Length(max=200)])
    due_date      = DateField('Due Date',    validators=[DataRequired()])
    reminder_days = SelectField('Remind me', choices=REMINDER_CHOICES)
    notes         = TextAreaField('Notes',   validators=[Length(max=500)])
    submit        = SubmitField('Add Task')

    def validate_due_date(self, field):
        """Prevents adding a task with a due date in the past or today."""
        if field.data and field.data <= date.today():
            raise ValidationError('Due date must be in the future.')


class TaskEditForm(FlaskForm):
    # Edit existing task form.
    title         = StringField('Task',      validators=[DataRequired(), Length(max=200)], id='edit_title')
    due_date      = DateField('Due Date',    validators=[DataRequired()], id='edit_due_date')
    reminder_days = SelectField('Remind me', choices=REMINDER_CHOICES, id='edit_reminder_days')
    notes         = TextAreaField('Notes',   validators=[Length(max=500)], id='edit_notes')
    status        = SelectField('Status',    choices=[('pending', 'Pending'), ('done', 'Done')], id='edit_status')
    submit        = SubmitField('Save Changes', id='edit_submit')
