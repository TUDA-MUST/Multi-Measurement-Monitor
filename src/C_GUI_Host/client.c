#include "client.h"
#include <stdlib.h>



//---------------CREATE A WAITING TAB TO BE ASSIGNED-----------------------
// button depreacated, but funcion used to assign clients
ClientInfo* create_waiting_tab(GtkWidget *notebook) {
    GtkWidget *label = gtk_label_new("Waiting...");
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL,10);
    gtk_notebook_append_page(GTK_NOTEBOOK(notebook), box, label);

    ClientInfo *info = g_new0(ClientInfo,1);
    g_mutex_init(&info->autosave_lock);
    info->tab_label = label;
    info->tab_content = box;
    info->notebook = notebook;

    /*                                                                      deprecated, as long as there a now waiting tabs in action
    GtkWidget *btn_close = gtk_button_new_with_label("Close Tab");
    gtk_box_pack_start(GTK_BOX(box), btn_close, FALSE, FALSE, 4);
    info->close_button = btn_close;
    g_signal_connect(btn_close, "clicked", G_CALLBACK(on_close_waiting_tab_clicked), info);
    */

    gtk_widget_show_all(box);
    return info;
}








// ----------------- MEMORY-FRIENDLY REMOVE CLIENT -------------------
void free_client_info(ClientInfo *info){
    if (!info) return;

    // Stop the worker and connection monitor before freeing client data
    g_atomic_int_set(&info->destroying, 1);
    g_atomic_int_set(&info->measurement_active, FALSE);
    if (info->monitor_id > 0) {
        g_source_remove(info->monitor_id);
        info->monitor_id = 0;
    }

    // Close socket if connected
    if (info->conn) {
        GSocket *sock = g_socket_connection_get_socket(info->conn);
        if (sock) g_socket_close(sock, NULL);
        if (info->measurement_thread) {
            g_thread_join(info->measurement_thread);
            info->measurement_thread = NULL;
        }
        g_object_unref(info->conn);
    }
    if (info->measurement_thread) {
        g_thread_join(info->measurement_thread);
        info->measurement_thread = NULL;
    }
    // Remove a pending autosave callback before freeing the client
    g_mutex_lock(&info->autosave_lock);
    if (info->autosave_source_id) {
        g_source_remove(info->autosave_source_id);
        info->autosave_source_id = 0;
    }
    g_mutex_unlock(&info->autosave_lock);
    g_mutex_clear(&info->autosave_lock);

    // Free ClientSettings
    if (info->settings) {
        free_gui_config(info->settings);
        info->settings = NULL;
    }

    // Free measurement buffer (paged)
    if (info->measurement_data) {
        for (uint64_t i = 0; i < info->allocated_pages; i++) {
            if (info->measurement_data[i]) {
                g_free(info->measurement_data[i]);
                info->measurement_data[i] = NULL;
            }
        }
        g_free(info->measurement_data);
        info->measurement_data = NULL;
    }

    // Free TimeSync buffer
    if (info->client_time_sync)
        g_free(info->client_time_sync);


    // Free autosave / temp-save data
    if (info->autosave_filepath) {
        g_free(info->autosave_filepath);
        info->autosave_filepath = NULL;
    }

    // Reset autosave state (not strictly required, but cleaner)
    info->autosave_initialized = FALSE;
    info->autosave_pending = FALSE;
    info->autosave_pages_to_write = 0;
    info->autosave_last_written_row = 0;

    // Remove notebook page (destroys all children, including widgets holding PreampData)
    if (info->notebook && info->tab_content) {
        gint page_num = gtk_notebook_page_num(GTK_NOTEBOOK(info->notebook),
                                              info->tab_content);
        if (page_num != -1)
            gtk_notebook_remove_page(GTK_NOTEBOOK(info->notebook), page_num);
    }

    // Destroy close button if it’s outside tab_content
    if (info->close_button) {
        gtk_widget_destroy(info->close_button);
        info->close_button = NULL;
    }

    // Free ClientInfo itself
    g_free(info);
}
