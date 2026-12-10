document.addEventListener('DOMContentLoaded', () => {
    const detalleBtns = document.querySelectorAll('[data-factura-id]');
    const visor = document.getElementById('factura-json-visor');

    detalleBtns.forEach((btn) => {
        btn.addEventListener('click', async () => {
            const id = btn.getAttribute('data-factura-id');
            if (!visor) return;
            visor.textContent = 'Cargando factura #' + id + '...';
            try {
                const resp = await fetch(`/api/v1/facturas/${id}/`);
                const data = await resp.json();
                visor.textContent = JSON.stringify(data, null, 2);
            } catch (err) {
                visor.textContent = 'Error consultando API: ' + err.message;
            }
        });
    });
});
