document.addEventListener("DOMContentLoaded", () => {

    // ===== 1. Показ/скрытие пароля (интерактивный элемент №1) =====
    document.querySelectorAll(".toggle-password").forEach((btn) => {
        btn.addEventListener("click", () => {
            const input = document.getElementById(btn.dataset.toggle);
            if (!input) return;
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            btn.textContent = show ? "🙈" : "👁";
        });
    });

    // ===== 2. Живой поиск по каталогу (интерактивный элемент №2) =====
    const search = document.getElementById("catalog-search");
    const grid = document.getElementById("catalog-grid");
    const counter = document.getElementById("catalog-counter");
    if (search && grid) {
        search.addEventListener("input", () => {
            const q = search.value.trim().toLowerCase();
            let shown = 0;
            grid.querySelectorAll(".catalog-card").forEach((card) => {
                const match = card.dataset.name.includes(q);
                card.style.display = match ? "" : "none";
                if (match) shown++;
            });
            if (counter) counter.textContent = "Показано: " + shown;
        });
    }

    // ===== 3. Клиентская валидация формы регистрации (ЛР1, п.7) =====
    const form = document.getElementById("register-form");
    if (!form) return;

    const setError = (id, message) => {
        const box = form.querySelector(`[data-error-for="${id}"]`);
        if (box) box.textContent = message || "";
    };

    form.addEventListener("submit", (event) => {
        let valid = true;

        const fullName = form.querySelector("#id_full_name");
        const username = form.querySelector("#id_username");
        const email = form.querySelector("#id_email");
        const pass1 = form.querySelector("#id_password1");
        const pass2 = form.querySelector("#id_password2");

        // очистить прошлые ошибки
        [fullName, username, email, pass1, pass2].forEach((f) => setError(f.id, ""));

        // обязательные поля
        const required = [
            [fullName, "Введите ФИО."],
            [username, "Введите логин."],
            [email, "Введите email."],
            [pass1, "Введите пароль."],
            [pass2, "Повторите пароль."],
        ];
        required.forEach(([field, msg]) => {
            if (!field.value.trim()) { setError(field.id, msg); valid = false; }
        });

        // формат email
        if (email.value.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) {
            setError(email.id, "Некорректный формат email.");
            valid = false;
        }

        // длина пароля
        if (pass1.value && pass1.value.length < 8) {
            setError(pass1.id, "Пароль должен содержать не менее 8 символов.");
            valid = false;
        }

        // совпадение паролей
        if (pass1.value && pass2.value && pass1.value !== pass2.value) {
            setError(pass2.id, "Пароли не совпадают.");
            valid = false;
        }

        if (!valid) {
            event.preventDefault(); // форма НЕ отправляется при ошибках
        }
        // если valid — форма уходит на сервер, где выполняется серверная валидация (ЛР2/ЛР3)
    });
});