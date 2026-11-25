import React from 'react';
import { Pressable, Text, View } from 'react-native';

import { eventStyles } from './events.styles';

type Choice<T extends string> = { value: T; label: string };

interface ChoicePickerProps<T extends string> {
  choices: Choice<T>[];
  value: T;
  onChange: (value: T) => void;
}

export function Choice_picker<T extends string>({
  choices,
  value,
  onChange,
}: ChoicePickerProps<T>) {
  return (
    <View style={eventStyles.row}>
      {choices.map((choice) => (
        <Pressable
          key={choice.value}
          style={[eventStyles.choice, choice.value === value && eventStyles.choiceSelected]}
          onPress={() => onChange(choice.value)}
        >
          <Text style={eventStyles.text}>{choice.label}</Text>
        </Pressable>
      ))}
    </View>
  );
}
