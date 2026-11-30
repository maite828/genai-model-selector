"""Mistral chat dialect: final text only, provider token counts, no thinking in output."""
from copy import deepcopy
from dataclasses import replace
from execution import InvalidOutput


def count(value):
    if value is not None and (type(value) is not int or value<0):
        raise InvalidOutput('invalid_usage')
    return value


class MistralChatCompletions:
    def payload(self,provider,request):
        body={'model':provider.model,'messages':[{'role':'user','content':request.prompt}],
              'stream':False,'max_tokens':request.output_tokens}
        if provider.temperature is not None:body['temperature']=provider.temperature
        if provider.reasoning_effort is not None:body['reasoning_effort']=provider.reasoning_effort
        if request.expected_format=='json' and provider.json_mode:
            body['response_format']={'type':'json_object'}
        return body

    def parse(self,data,expected_format):
        from external import ChatCompletions
        normalized=deepcopy(data)
        choices=normalized.get('choices')
        if not isinstance(choices,list) or len(choices)!=1:raise InvalidOutput('unexpected_choices')
        message=choices[0]['message'];content=message.get('content')
        if isinstance(content,list):
            text=[]
            for chunk in content:
                if not isinstance(chunk,dict):raise InvalidOutput('invalid_mistral_chunk')
                if chunk.get('type')=='text' and isinstance(chunk.get('text'),str):text.append(chunk['text'])
                elif chunk.get('type')=='thinking':continue
                else:raise InvalidOutput('unsupported_mistral_chunk')
            message['content']=''.join(text)
        generation=ChatCompletions().parse(normalized,expected_format)
        usage=data.get('usage') or {}
        detail=usage.get('completion_tokens_details')
        if detail is not None and not isinstance(detail,dict):raise InvalidOutput('invalid_usage')
        nested=count(detail.get('reasoning_tokens')) if detail else None
        direct=count(usage.get('reasoning_tokens'))
        if nested is not None and direct is not None and nested!=direct:raise InvalidOutput('inconsistent_reasoning_usage')
        reasoning=nested if nested is not None else direct
        total=generation.output_tokens
        if total is not None and reasoning is not None and reasoning>total:raise InvalidOutput('inconsistent_reasoning_usage')
        answer=total-reasoning if total is not None and reasoning is not None else None
        prompt_detail=usage.get('prompt_tokens_details')
        if prompt_detail is not None and not isinstance(prompt_detail,dict):raise InvalidOutput('invalid_usage')
        cached=count(prompt_detail.get('cached_tokens')) if prompt_detail else None
        if cached is not None and generation.input_tokens is not None and cached>generation.input_tokens:
            raise InvalidOutput('inconsistent_cached_usage')
        source='completion_tokens_details.reasoning_tokens' if nested is not None else 'usage.reasoning_tokens' if direct is not None else None
        return replace(generation,reasoning_tokens=reasoning,answer_tokens=answer,cached_input_tokens=cached,
                       token_breakdown_source=source,answer_tokens_basis='completion_minus_reasoning' if answer is not None else None)
