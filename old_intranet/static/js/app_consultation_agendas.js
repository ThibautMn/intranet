var tpl = `
    <div>
        <h1>Agenda de {{cur_agenda.name}}</h1>
        <iframe style="height: 750px; width: 100%; margin-top: 10px;" :src="cal_url"></iframe>
    </div>
`

Vue.component('calframe', {
    template: tpl,
    props: ['cur_agenda'],
    data: () => {
        return {
            cur_agenda: this.cur_agenda,
        }
    },
    computed: {
        cal_url: function(){
            return 'http://mail.espaces-naturels.fr/home/'+this.cur_agenda.email+'/Calendar.html?view=workWeek';
        }
    }
});

var app = new Vue({
    el: '#vue_app',
    data: {
        cur_agenda: ''
    },
});

