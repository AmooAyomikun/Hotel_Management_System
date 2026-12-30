function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

$.ajaxSetup({
    beforeSend: function(xhr, settings) {
        if (!this.crossDomain) {
            xhr.setRequestHeader("X-CSRFToken", csrftoken);
        }
    }
});

// ─── Add To Selection ────────────────────────────────────────────────────────
// Use $(document).off().on() to guarantee only ONE handler is ever registered,
// no matter how many times this file is executed or how many times jQuery reloads.
$(document).off("click", ".add-to-selection").on("click", ".add-to-selection", function(e) {
    e.preventDefault();
    e.stopImmediatePropagation();

    let button        = $(this);
    let id            = button.attr("data-index");

    let hotel_id      = $("#id").val();
    let room_id       = $(".room_id_" + id).val();
    let room_number   = $(".room_number_" + id).val();
    let hotel_name    = $("#hotel_name").val();
    let room_name     = $("#room_name").val();
    let room_price    = $("#room_price").val();
    let number_of_beds = $("#number_of_beds").val();
    let room_type     = $("#room_type").val();
    let room_capacity = parseInt($("#room_capacity").val());
    let checkin       = $("#checkin").val();
    let checkout      = $("#checkout").val();
    let adult         = parseInt($("#adult").val()) || 1;
    let children      = parseInt($("#children").val()) || 0;
    let total_guests  = adult + children;

    // ── Capacity validation ──────────────────────────────────────────────────
    if (!isNaN(room_capacity) && room_capacity > 0 && total_guests > room_capacity) {
        // Read hotel detail URL from a hidden field set in the template
        let hotel_url = $("#hotel_detail_url").val() || document.referrer || "/";
        Swal.fire({
            icon: 'warning',
            title: 'Too Many Guests',
            html: 'This room holds <strong>' + room_capacity + '</strong> guest(s), ' +
                  'but you selected <strong>' + total_guests + '</strong>.<br><br>' +
                  'Please go back and reduce the number of guests, or choose a room with a higher capacity.',
            confirmButtonColor: '#8400ff',
            confirmButtonText: 'OK, Go Back',
        }).then(function() {
            window.location.href = hotel_url;
        });
        return false; // hard stop
    }

    $.ajax({
        url: '/booking/add_to_selection/',
        data: {
            'id':            id,
            'hotel_id':      hotel_id,
            'room_id':       room_id,
            'room_number':   room_number,
            'hotel_name':    hotel_name,
            'room_name':     room_name,
            'room_price':    room_price,
            'number_of_beds': number_of_beds,
            'room_type':     room_type,
            'checkin':       checkin,
            'checkout':      checkout,
            'adult':         adult,
            'children':      children,
        },
        dataType: 'json',
        beforeSend: function() {
            button.html("<i class='fas fa-spinner fa-spin'></i> Processing...");
        },
        success: function(response) {
            $(".room-count").text(response.total_selected_items);
            button.html("<i class='fas fa-check'></i> Added To Selection");
            button.prop('disabled', true).css('opacity', '0.7');

            // Show "Proceed" button below the card
            if ($('#proceed-to-selection-btn').length === 0) {
                button.closest('.col-md-4, .col-sm-6, div[class*="col"]').append(
                    '<a href="/selected_rooms/" id="proceed-to-selection-btn" ' +
                    'class="button margin-top-10" ' +
                    'style="display:block;text-align:center;background:#27ae60;border-color:#27ae60;">' +
                    '<i class="fa fa-arrow-right"></i> Proceed to Selected Rooms (' + response.total_selected_items + ')' +
                    '</a>'
                );
            } else {
                $('#proceed-to-selection-btn').html(
                    '<i class="fa fa-arrow-right"></i> Proceed to Selected Rooms (' + response.total_selected_items + ')'
                );
            }

            Swal.mixin({ toast: true, position: 'top', showConfirmButton: false, timer: 2000 })
                .fire({ icon: 'success', title: 'Room added! Proceed to checkout when ready.' });
        },
        error: function() {
            button.html("<i class='fas fa-shopping-cart'></i> Add To Selection");
            Swal.fire({ icon: 'error', title: 'Something went wrong. Please try again.' });
        }
    });
});


// ─── Delete from selection ───────────────────────────────────────────────────
$(document).off("click", ".delete-item").on("click", ".delete-item", function() {
    let id     = $(this).attr('data-item');
    let button = $(this);

    Swal.fire({
        title: 'Remove this room?',
        text: "You won't be able to revert this!",
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#8400ff',
        cancelButtonColor:  '#d33',
        confirmButtonText:  'Yes, remove it!',
    }).then((result) => {
        if (result.isConfirmed) {
            $.ajax({
                url: '/booking/delete_selection/',
                data: { 'id': id },
                dataType: 'json',
                beforeSend: function() {
                    button.html("<i class='fas fa-spinner fa-spin'></i>");
                },
                success: function(res) {
                    $(".room-count").text(res.total_selected_items);
                    $(".selection-list").html(res.data);
                    Swal.fire('Removed!', 'The room has been removed from your selection.', 'success');
                },
                error: function() {
                    Swal.fire('Error!', 'There was a problem removing the room.', 'error');
                    button.html('<i class="fas fa-trash"></i> Remove');
                }
            });
        }
    });
});


// ─── Room status polling ─────────────────────────────────────────────────────
function makeAjaxCall() {
    $.ajax({
        url: '/hotel/update_room_status/',
        type: 'GET',
        success: function() { /* silent */ },
    });
}
setInterval(makeAjaxCall, 30000); // poll every 30 seconds, not 3
