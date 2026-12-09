
# Импортируем библиотеки
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Настройки приложения
st.set_page_config(
    page_title="Аналитика магазина",
    page_icon="📊",
    layout="wide"
)

# 1. Загрузка данных

@st.cache_data
def load_data():
    data_path = Path(__file__).parent / "data"

    orders = pd.read_csv(data_path / "orders.csv")
    users = pd.read_csv(data_path / "users.csv")
    items = pd.read_csv(data_path / "items.csv")

    return orders, users, items

orders, users, items = load_data()
st.title("Аналитика магазина")

# 2. Объединение таблиц

# Объединяем orders с users по user_id
df = orders.merge(users, on='user_id', how='left')
# Объединяем с items по item_id
df = df.merge(items, on='item_id', how='left')
# Рассчитаем выручку по каждому заказу
df['revenue'] = df['quantity'] * df['price_per_unit']

# 3. Очистка данных

# Проверяем пропуски
missing_values = df.isnull().sum()

# Приводим колонки с датой к формату datetime
df['order_date'] = pd.to_datetime(df['order_date'], errors='coerce')
df['registration_date'] = pd.to_datetime(df['registration_date'], errors='coerce')

# Приводим колонки с числами к нужным типам
numeric_columns = [
    'order_id',
    'user_id',
    'item_id',
    'quantity',
    'price_per_unit',
    'base_price',
    'revenue'
]

for col in numeric_columns:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Удаляем строки с отсутствующими основными данными
df = df.dropna(
    subset=[
        'order_id',
        'user_id',
        'item_id',
        'order_date',
        'quantity',
        'price_per_unit'
    ]
).copy()

# Заполняем пропуски в текстовых колонках
text_columns = [
    'user_name',
    'city',
    'user_segment',
    'item_name',
    'category',
    'supplier'
]

for col in text_columns:
    df[col] = df[col].fillna('Unknown')

# Удаляем некорректные значения
df = df[
    (df['quantity'] > 0) &
    (df['price_per_unit'] >= 0)
].copy()

# Повторно рассчитываем выручку
df['revenue'] = df['quantity'] * df['price_per_unit']

# Проверяем результат очистки
if df.empty:
    st.error("Нет данных для отображения.")
    st.stop()

# 4. Создание вкладок

tab1, tab2, tab3, tab4 = st.tabs([
    "Сырые данные",
    "Ключевые показатели",
    "Визуализация",
    "Аналитические выводы"
])

# 5. Создание дашборда в Streamlit:
#5.1 Сырые данные

with tab1:
    st.header("Сырые данные")
    st.write("Полная таблица заказов с информацией о пользователях и товарах")

# Добавим фильтрацию по категориям
    categories = ['Все категории'] + sorted(df['category'].unique().tolist())

    selected_category = st.selectbox("Категория:", categories)

# Добавим фильтрацию по датам
    min_date = df['order_date'].min().date()
    max_date = df['order_date'].max().date()

    date_range = st.date_input("Период:", value=(min_date, max_date), min_value=min_date, max_value=max_date)

# Копируем таблицу для фильтрации
    filtered_df = df.copy()

# Применяем фильтр по категории
    if selected_category != 'Все категории': filtered_df = filtered_df[filtered_df['category'] == selected_category]

# Применяем фильтр по дате
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_date, end_date = date_range

        filtered_df = filtered_df[(filtered_df['order_date'].dt.date >= start_date) & (filtered_df['order_date'].dt.date <= end_date)]

# Отобразим полученные данные в таблице
    st.dataframe(filtered_df, use_container_width=True)
    st.write(f"Кол-во отображаемых записей: {len(filtered_df)}")

# 5.2 Ключевые показатели
# Рассчитаем ключевые показатели
total_orders = df['order_id'].nunique()
total_revenue = df['revenue'].sum()
unique_users = df['user_id'].nunique()
average_check = (total_revenue / total_orders if total_orders > 0 else 0)

with tab2:
    st.header("Ключевые показатели магазина")
    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)

    col1.metric("Общее кол-во заказов", total_orders)
    col2.metric("Общая выручка", f"{total_revenue:,.2f} руб.")
    col3.metric("Кол-во уникальных пользователей", unique_users)
    col4.metric("Средний чек", f"{average_check:.2f} руб.")

# 5.3 Графики

with tab3:
    st.header("Графики")

# Выведем топ из 10 товаров
    st.subheader("Топ 10 товаров по выручке")

    top_products = (df.groupby('item_name')['revenue'].sum().sort_values(ascending=False).head(10))

    fig1, ax1 = plt.subplots(figsize=(10, 5))

    top_products.sort_values().plot(kind='barh', color='green', ax=ax1)

    ax1.set_title('Топ 10 товаров по выручке')
    ax1.set_xlabel('Выручка, руб.')
    ax1.set_ylabel('Название товара')
    ax1.grid(axis='x', alpha=0.3)

    fig1.tight_layout()

    st.pyplot(fig1)
    plt.close(fig1)

# Рассчитаем выручку по категориям товаров
    st.subheader("Выручка по категориям товаров")

    category_revenue = (df.groupby('category')['revenue'].sum().sort_values(ascending=False))

    fig2, ax2 = plt.subplots(figsize=(10, 5))

    category_revenue.plot(kind='pie', autopct='%1.1f%%', startangle=90, ax=ax2)

    ax2.set_title('Доля категорий в общей выручке')
    ax2.set_ylabel('')

    fig2.tight_layout()

    st.pyplot(fig2)
    plt.close(fig2)

# Рассчитаем кол-во заказов по дням недели
    st.subheader("Кол-во заказов по дням недели")

# Вывод дня недели
    df['weekday'] = df['order_date'].dt.dayofweek

# Вывод названия дней недели
    weekday_names = {
        0: 'Понедельник',
        1: 'Вторник',
        2: 'Среда',
        3: 'Четверг',
        4: 'Пятница',
        5: 'Суббота',
        6: 'Воскресенье'
    }

# Рассчитываем уникальные заказы
    orders_by_weekday = (df.groupby('weekday')['order_id'].nunique().reindex(range(7), fill_value=0))

    orders_by_weekday.index = [weekday_names[i] for i in orders_by_weekday.index]

    fig3, ax3 = plt.subplots(figsize=(10, 5))

    orders_by_weekday.plot(kind='bar', color='blue', ax=ax3)

    ax3.set_title('Кол-во заказов по дням недели')
    ax3.set_xlabel('День недели')
    ax3.set_ylabel('Кол-во заказов')
    ax3.tick_params(axis='x', rotation=30)
    ax3.grid(axis='y', alpha=0.3)

    fig3.tight_layout()

    st.pyplot(fig3)
    plt.close(fig3)

# 5.4 Аналитические выводы

with tab4:

    st.header("Выводы")
    st.markdown("""
    ### 1. Основная выручка приходится на категорию - "Электроника"

    Размер выручки - 53 269.94 руб., около 54,6% общей выручки.

    ### 2. Лидер продаж - "Ноутбук ASUS VivoBook"

    Размер выручки по товару - 14 995 рублей.

    ### 3. Пик заказов наблюдается в пятницу.

    В пятницу было оформлено 9 заказов.

    ### 4. Общие результаты работы магазина

    За исследуемый период в магазине было совершено 40 заказов
    на общую сумму 97.5 тыс.рублей.

    Кол-во уникальных покупателей - 25 человек,
    средний чек составил - 2438.55.
    """)

# Конец 
st.sidebar.success("Данные успешно загружены!")
st.sidebar.write("Аналитика магазина")

