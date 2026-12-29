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

$(document).ready(function(){
$(document).on("click", ".add-to-selection", function(){
        let button = $(this)
        let id = button.attr("data-index")

        let hotel_id       = $("#id").val()
        let room_id        = $(`.room_id_${id}`).val()
        let room_number    = $(`.room_number_${id}`).val()
        let hotel_name     = $("#hotel_name").val()
        let room_name      = $("#room_name").val()
        let room_price     = $("#room_price").val()
        let number_of_beds = $("#number_of_beds").val()
        let room_type      = $("#room_type").val()
        let room_capacity  = parseInt($("#room_capacity").val())
        let checkin        = $("#checkin").val()
        let checkout       = $("#checkout").val()
        let adult          = parseInt($("#adult").val()) || 1
        let children       = parseInt($("#children").val()) || 0
        let total_guests   = adult + children

        // --- Capacity validation ---
        if (!isNaN(room_capacity) && room_capacity > 0 && total_guests > room_capacity) {
            if (typeof Swal !== 'undefined') {
                Swal.fire({
                    icon: 'warning',
                    title: 'Too Many Guests',
                    html: 'This room holds <strong>' + room_capacity + '</strong> guest(s), ' +
                          'but you selected <strong>' + total_guests + '</strong>.<br>' +
                          'Please reduce the number of guests or choose a larger room type.',
                    confirmButtonColor: '#8400ff',
                });
            } else {
                alert('Too many guests! This room holds ' + room_capacity + ' person(s) but you selected ' + total_guests + '.');
            }
            return; // block — do not add to selection
        }

        $.ajax({
            url:'/booking/add_to_selection/',
            data: {
                'id': id,
                'hotel_id': hotel_id,
                'room_id': room_id,
                'room_number': room_number,
                'hotel_name': hotel_name,
                'room_name': room_name,
                'room_price': room_price,
                'number_of_beds': number_of_beds,
                'room_type': room_type,
                'checkin': checkin,
                'checkout': checkout,
                'adult': adult,
                'children': children,
            },
            dataType: 'json',
            beforeSend: function(){
                console.log("Sending data to server...");
                
                button.html("<i class='fas fa-spinner fa-spin'></i> Processing... ")
            },
            success: function(response){
                console.log(response);
                $(".room-count").text(response.total_selected_items);
                button.html("<i class='fas fa-check'></i> Added To Selection");
                button.prop('disabled', true).css('opacity', '0.7');

                // Show a clear next-step prompt below the button
                var card = button.closest('.utf_price_plan_features, div');
                if ($('#proceed-to-selection-btn').length === 0) {
                    card.closest('.col-md-4, .col-md-3, .col-sm-6').append(
                        '<a href="/selected_rooms/" id="proceed-to-selection-btn" ' +
                        'class="button margin-top-10" ' +
                        'style="display:block; text-align:center; background:#27ae60; border-color:#27ae60;">' +
                        '<i class="fa fa-arrow-right"></i> Proceed to Selected Rooms (' + response.total_selected_items + ')' +
                        '</a>'
                    );
                } else {
                    $('#proceed-to-selection-btn').html(
                        '<i class="fa fa-arrow-right"></i> Proceed to Selected Rooms (' + response.total_selected_items + ')'
                    );
                }

                // Also show a toast
                const Toast = Swal.mixin({
                    toast: true,
                    position: 'top',
                    showConfirmButton: false,
                    timer: 2000,
                });
                Toast.fire({ icon: 'success', title: 'Room added! Proceed to checkout when ready.' });
            }
            
        })
    })

})

// Delete Items from cart
$(document).on('click', '.delete-item', function() {
    let id = $(this).attr('data-item');
    let button = $(this);
    
    Swal.fire({
        title: "Are you sure you want to delete this room?",
        text: "You won't be able to revert this!",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, delete it!"
    }).then((result) => {
        if (result.isConfirmed) {
            $.ajax({
                url: '/booking/delete_selection/',
                data: {
                    'id': id,
                },
                dataType: 'json',
                beforeSend: function() {
                    button.html("<i class='fas fa-spinner fa-spin'></i>");
                },
                success: function(res) {
                    console.log(res.total_selected_items);
                    $(".room-count").text(res.total_selected_items);
                    $(".selection-list").html(res.data);
                    Swal.fire(
                        'Deleted!',
                        'The room has been deleted.',
                        'success'
                    );
                },
                error: function() {
                    Swal.fire(
                        'Error!',
                        'There was a problem deleting the room.',
                        'error'
                    );
                    button.html("Delete"); // Reset button text
                }
            });
        }
    });
});
// $(document).on('click','.delete-item',function() {
//     let id = $(this).attr('data-item');
//     // console.log(id)
//     let button = $(this);

//     Swal.fire({
//         title: "Are you sure you want to delete this room?",
//         text: "You won't be able to revert this!",
//         icon: "warning",
//         showCancelButton: true,
//         confirmButtonColor: "#3085d6",
//         cancelButtonColor: "#d33",
//         confirmButtonText: "Yes, delete it!"
//     }).then(result) => {
//         if (result.isConfirmed) {
//             $.ajax({
//                 url:'/booking/delete_selection/',
//                 data:{
//                     'id':id,
//                 },
//                 dataType:'json',
//                 beforeSend:function(){
//                     button.html("<i class='fas fa-spinner fa-spin'></i>");
//                 },
//                 success:function(res){
//                     console.log(res.total_selected_item)
//                     $(".room-count").text(res.total_selected_items);
//                     $(".selection-list").html(res.data);
//                 },  
//             });
//         }
//     };
// });    

    


function makeAjaxCall() {
    $.ajax({
        url: '/hotel/update_room_status/',
        type: 'GET',
        success: function(data) {
            console.log("Checked Rooms");
        },
    });
}

setInterval(makeAjaxCall, 3000);



// Add to bookmark

// makeAjaxCall();

// $(document).on('change', '#noti-status', function(){
//     const query = $(this).val()
    
//     $.ajax({
//         url:"/dashboard/notification_filter/",
//         beforeSend: function(){
//             console.log("Sending Data...");
//         },
//         data: {
//             "query": query
//         },
//         success: function(res){
//             console.log(res.data);
//             $(".noti-div-main").html(res.data);

//         }
//     })
// })