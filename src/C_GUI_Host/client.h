#ifndef CLIENT_H
#define CLIENT_H

#include <gtk/gtk.h>
#include <gio/gio.h>
#include <stdint.h>
#include "settings.h"


#define MAX_NUM_MESUREMENT_PAGES 12000000
#define PAGE_SIZE_BYTES (1 << 19) //524288

// --------------------
// Time synchronization
// --------------------
typedef struct {
    struct timespec sent;
    struct timespec received;
    float local_time;
} ClientTime;



// --------------------
// Main client info
// --------------------
typedef struct _ClientInfo{
    GSocketConnection *conn;
    GtkWidget *tab_label;
    GtkWidget *tab_content;
    GtkWidget *left_settings_box;
    GtkWidget *notebook;
    GtkWidget *close_button;
    GtkWidget *status_label;
    GuiConfig *settings;
    guint monitor_id;
    gint destroying;

    /* ---- Measurement Buffer Fields ---- */
    uint64_t duration_seconds;
    ClientTime *client_time_sync;   // Buffer of collected client time synchronisation data
    uint64_t allocated_client_times;// number of allocated ClientTime structs
    uint64_t time_write_index;      // For client_time_sync entries
    float **measurement_data;       // table of buffers: rows of n floats
    uint64_t allocated_pages;       // number of currently allocated pages
    uint64_t allocated_samples;     // Allocated number of rows
    uint64_t write_index;           // Current row index
    gboolean measurement_active;    // TRUE after Start, FALSE after stop/end
    gint measurement_failed;        // worker reports a send failure to the connection monitor
    GThread *measurement_thread;    // background thread for measurement

    //------------- Temp-Save data ---------------------//
    uint64_t autosave_last_written_row;
    gboolean autosave_initialized;
    gboolean autosave_pending;
    GMutex autosave_lock;           // protects autosave_source_id
    guint autosave_source_id;       // pending idle callback, or 0
    size_t autosave_pages_to_write;
    char *autosave_filepath;
} ClientInfo;

// --------------------
// Client tab management
// --------------------
ClientInfo* create_waiting_tab(GtkWidget *notebook);        //creates waiting tab and allocates space for client
void free_client_info(ClientInfo *info);                    //cleanly frees ClientInfo

#endif // CLIENT_H
