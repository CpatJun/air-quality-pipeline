{% macro clean_num(column) %}
    case
        when try_cast({{ column }} as double) < 0 then null
        else try_cast({{ column }} as double)
    end
{% endmacro %}